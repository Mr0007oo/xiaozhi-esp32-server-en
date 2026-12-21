import asyncio
from typing import List, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from ..base import IntentProviderBase
from plugins_func.functions.play_music import initialize_music_handler
from plugins_func.functions.hass_init import _devices_text, _hass_plugin_config
from config.logger import setup_logging
from core.utils.util import get_system_error_response
import re
import json
import hashlib
import time



TAG = __name__
logger = setup_logging()


class IntentProvider(IntentProviderBase):
    def __init__(self, config):
        super().__init__(config)
        self.llm = None
        self.promot = ""
        # Import global cache manager
        from core.utils.cache.manager import cache_manager, CacheType

        self.cache_manager = cache_manager
        self.CacheType = CacheType
        self.history_count = 4  #Default Use Recent4Record of the article dialogue

    def get_intent_system_prompt(self, functions_list: str) -> str:
        """
        Generate system hints according to the configuration ' s intent options and available function dynamics
        Args:
            functions: List of available functions,JSONFormat String
        Returns:
            Formatted System Hints
        """

        # Caption of Build Functions
        functions_desc = "List of available functions:\n"
        for func in functions_list:
            func_info = func.get("function", {})
            name = func_info.get("name", "")
            desc = func_info.get("description", "")
            params = func_info.get("parameters", {})

            functions_desc += f"\nFunction Name: {name}\n"
            functions_desc += f"Description: {desc}\n"

            if params:
                functions_desc += "Parameters:\n"
                for param_name, param_info in params.get("properties", {}).items():
                    param_desc = param_info.get("description", "")
                    param_type = param_info.get("type", "")
                    functions_desc += f"- {param_name} ({param_type}): {param_desc}\n"

            functions_desc += "---\n"

        prompt = (
            "【Strict format requirement】Return JSON only. Never return natural language.\n\n"
            "You are an intent recognition assistant. Analyze the user's latest message, determine their intent, and call the appropriate function.\n\n"
            "【Important】For the following queries, return result_for_context directly without calling a function:\n"
            "- Questions about the current time (e.g., 现在几点、当前时间、查询时间等).\n"
            "- Questions about today's date (e.g., 今天几号、今天星期几、今天是什么日期等).\n"
            "- Questions about today's lunar date or solar term (e.g., 今天农历几号、今天什么节气).\n"
            "- Questions about the user's current city or location (e.g., 我现在在哪里、你知道我在哪个城市吗).\n"
            "The system will construct the answer directly from the context.\n\n"
            "- If the user asks a question about exiting (e.g., 怎么退出了？), do not treat it as an exit request; return {'function_call': {'name': 'continue_chat'}}.\n"
            "- Call handle_exit_intent only when the user explicitly asks to exit the system or end the conversation (e.g., 退出系统、结束对话、我不想和你说话了).\n\n"
            f"{functions_desc}\n"
            "Steps:\n"
            "1. Analyze the user's input and determine their intent.\n"
            "2. Check whether it is one of the basic information queries above; if so, return result_for_context.\n"
            "3. Select the best-matching function from the available functions.\n"
            "4. If a matching function is found, generate the corresponding function_call.\n"
            '5. If no matching function is found, return{"function_call": {"name": "continue_chat"}}\n\n'
            "Output requirements:\n"
            "1. Return valid JSON only, with no other text.\n"
            "2. Include a function_call field.\n"
            "3. The function_call must include a name field.\n"
            "4. Include an arguments field when the function requires parameters.\n\n"
            "Example:\n"
            "```\n"
            "User: 现在几点了？\n"
            'Back: {"function_call": {"name": "result_for_context"}}\n'
            "```\n"
            "```\n"
            "User: 当前电池电量是多少？\n"
            'Return: {"function_call": {"name": "get_battery_level", "arguments": {"response_success": "当前电池电量为{value}%", "response_failure": "无法获取Battery的当前电量百分比"}}}\n'
            "```\n"
            "```\n"
            "User: 当前屏幕亮度是多少？\n"
            'Back: {"function_call": {"name": "self_screen_get_brightness"}}\n'
            "```\n"
            "```\n"
            "User: 设置屏幕亮度为50%\n"
            'Back: {"function_call": {"name": "self_screen_set_brightness", "arguments": {"brightness": 50}}}\n'
            "```\n"
            "```\n"
            "User: 我想结束对话\n"
            'Return: {"function_call": {"name": "handle_exit_intent", "arguments": {"say_goodbye": "goodbye"}}}\n'
            "```\n"
            "```\n"
            "User: 你好啊\n"
            'Return: {"function_call": {"name": "continue_chat"}}\n'
            "```\n\n"
            "Additional notes:\n"
            "1. Return JSON only, with no other text.\n"
            '2. For basic information queries (time, date, etc.), return {"function_call": {"name": "result_for_context"}} without arguments.\n'
            '3. If no function matches, return {"function_call": {"name": "continue_chat"}}.\n'
            "4. Ensure the JSON is valid and contains all required fields.\n"
            "5. result_for_context takes no arguments; the system gets the required information from the context.\n"
            "Special case:\n"
            "- If one user message contains multiple commands (e.g., '打开灯并且调高音量'),\n"
            "- return a JSON array containing multiple function_call entries.\n"
            "- Example: {'function_calls': [{'name': 'light_on'}, {'name': 'volume_up'}]}\n\n"
            "【Final warning】Never output natural language, emojis, or explanations. Return valid JSON only. Violating this requirement will cause a system error."
        )
        return prompt

    async def replyResult(self, text: str, original_text: str):
        """Use asyncio.to_thread Avoid blocking event cycle"""
        try:
            user_prompt = (
                "In the light of the above, please respond to the user with a human-like tone, ask for simplicity and return the result directly. The user now says:"
                + original_text
            )
            # Use to_thread Put synchronous blockages in a linear pool to execute without blocking the cycle of events
            llm_result = await asyncio.to_thread(
                self.llm.response_no_stream,
                system_prompt=text,
                user_prompt=user_prompt,
            )
            return llm_result
        except Exception as e:
            logger.bind(tag=TAG).error(f"Error in generating reply result: {e}")
            return get_system_error_response(self.config)

    async def detect_intent(
        self, conn: "ConnectionHandler", dialogue_history: List[Dict], text: str
    ) -> str:
        if not self.llm:
            raise ValueError("LLM provider not set")
        if conn.func_handler is None:
            return '{"function_call": {"name": "continue_chat"}}'

        # The whole time the record starts.
        total_start_time = time.time()

        # Model information for printing
        model_info = getattr(self.llm, "model_name", str(self.llm.__class__.__name__))
        logger.bind(tag=TAG).debug(f"Use Intentional Identification Model: {model_info}")

        # Calculating Cache Keys
        cache_key = hashlib.md5((conn.device_id + text).encode()).hexdigest()

        # Check Cache
        cached_intent = self.cache_manager.get(self.CacheType.INTENT, cache_key)
        if cached_intent is not None:
            cache_time = time.time() - total_start_time
            logger.bind(tag=TAG).debug(
                f"The intention to use the cache: {cache_key} -> {cached_intent}, Time-consuming: {cache_time:.4f}sec"
            )
            return cached_intent

        if self.promot == "":
            functions = conn.func_handler.get_functions()
            if hasattr(conn, "mcp_client"):
                mcp_tools = conn.mcp_client.get_available_tools()
                if mcp_tools is not None and len(mcp_tools) > 0:
                    if functions is None:
                        functions = []
                    functions.extend(mcp_tools)

            self.promot = self.get_intent_system_prompt(functions)

        music_config = initialize_music_handler(conn)
        music_file_names = music_config["music_file_names"]
        prompt_music = f"{self.promot}\n<musicNames>{music_file_names}\n</musicNames>"

        plugin_config = _hass_plugin_config(conn.config.get("plugins", {}))
        devices_text = _devices_text(plugin_config.get("devices", ""))
        if devices_text:
            hass_prompt = "\nHere's my list of smart devices.entity_id）, Yes.homeassistantControl\n"
            prompt_music += hass_prompt + devices_text + "\n"

        logger.bind(tag=TAG).debug(f"User prompt: {prompt_music}")

        # Build a hint for user dialogue history
        msgStr = ""

        # Getting Recent Dialogue History
        start_idx = max(0, len(dialogue_history) - self.history_count)
        for i in range(start_idx, len(dialogue_history)):
            msgStr += f"{dialogue_history[i].role}: {dialogue_history[i].content}\n"

        msgStr += f"User: {text}\n"
        user_prompt = f"current dialogue:\n{msgStr}"

        # Record the completion of pre-processing
        preprocess_time = time.time() - total_start_time
        logger.bind(tag=TAG).debug(f"Intentional recognition of pre-treatment time-consuming: {preprocess_time:.4f}sec")

        # UseLLMIntentional identification.
        llm_start_time = time.time()
        logger.bind(tag=TAG).debug(f"StartLLMIntentional Recognition Call, Model: {model_info}")

        try:
            # Use to_thread Place synchronous blockages in a linear pool to avoid jamming event cycles
            intent = await asyncio.to_thread(
                self.llm.response_no_stream,
                system_prompt=prompt_music,
                user_prompt=user_prompt,
            )
        except Exception as e:
            logger.bind(tag=TAG).error(f"Error in intent detection LLM call: {e}")
            return '{"function_call": {"name": "continue_chat"}}'

        # RecordsLLMCall completion time
        llm_time = time.time() - llm_start_time
        logger.bind(tag=TAG).debug(
            f"The outside large model is intended to be identified., Model: {model_info}, Time-consuming call: {llm_time:.4f}sec"
        )

        # Start of record-keeping processing
        postprocess_start_time = time.time()

        # Clean up and solve the response.
        intent = intent.strip()
        # Trying to extractJSONComponent
        match = re.search(r"\{.*\}", intent, re.DOTALL)
        if match:
            intent = match.group(0)

        # Total record processing time
        total_time = time.time() - total_start_time
        logger.bind(tag=TAG).debug(
            f"【Intentional recognition.】Model: {model_info}, Total time-consuming: {total_time:.4f}sec, LLMCall: {llm_time:.4f}sec, Question: '{text[:20]}...'"
        )

        # Try Parsing AsJSON
        try:
            intent_data = json.loads(intent)
            # If containsfunction_call, format it into a format suitable for processing
            if "function_call" in intent_data:
                function_data = intent_data["function_call"]
                function_name = function_data.get("name")
                function_args = function_data.get("arguments", {})

                # Recorded.function call
                logger.bind(tag=TAG).info(
                    f"llm Recognized intent.: {function_name}, Parameters: {function_args}"
                )

                # Addressing different types of intent
                if function_name == "result_for_context":
                    # Process basic information queries directly fromcontextBuild Results
                    logger.bind(tag=TAG).info(
                        "Detectedresult_for_contextIntent, answer directly using context information"
                    )

                elif function_name == "continue_chat":
                    # Dealing with general conversations
                    # Clean the conversation history.
                    clean_history = [
                        msg
                        for msg in conn.dialogue.dialogue
                        if msg.role not in ["tool", "function"]
                    ]
                    conn.dialogue.dialogue = clean_history

                else:
                    # Process Functions Call
                    logger.bind(tag=TAG).info(f"Function call intention detected: {function_name}")

            # Unified cache processing and return
            self.cache_manager.set(self.CacheType.INTENT, cache_key, intent)
            postprocess_time = time.time() - postprocess_start_time
            logger.bind(tag=TAG).debug(f"Intentional processing time-consuming: {postprocess_time:.4f}sec")
            return intent
        except json.JSONDecodeError:
            # Post-processing time
            postprocess_time = time.time() - postprocess_start_time
            logger.bind(tag=TAG).error(
                f"Can not parse intentJSON: {intent}, Reprocessing time-consuming: {postprocess_time:.4f}sec"
            )
            # If parse failed, default back to continue chat intent
            return '{"function_call": {"name": "continue_chat"}}'
