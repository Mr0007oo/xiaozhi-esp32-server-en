from config.logger import setup_logging
from openai import OpenAI
from urllib.parse import urlsplit
import json
from core.providers.llm.base import LLMProviderBase

TAG = __name__
logger = setup_logging()


class LLMProvider(LLMProviderBase):
    def __init__(self, config):
        self.model_name = config.get("model_name")
        self.base_url = (
            str(config.get("base_url") or "").strip() or "http://localhost:11434"
        ).rstrip("/")
        # Compatibility to process user input of full endpoints
        if self.base_url.endswith("/chat/completions"):
            self.base_url = self.base_url[:-len("/chat/completions")].rstrip("/")
        # Initialize OpenAI client with Ollama base URL
        # Pure Host Address Supplement/v1（OllamaDefault engagement; address with path respects user input, no longer rewrite
        if not urlsplit(self.base_url).path.strip("/"):
            self.base_url = f"{self.base_url}/v1"

        self.client = OpenAI(
            base_url=self.base_url,
            api_key=config.get("api_key") or "ollama",
        )

        # Check it out.qwen3Model
        self.is_qwen3 = self.model_name and self.model_name.lower().startswith("qwen3")

    def response(self, session_id, dialogue, **kwargs):
        # Ifqwen3Model, add to user's last message/no_thinkCommand
        if self.is_qwen3:
            # Copy the dialogue list to avoid modifying the original dialogue
            dialogue_copy = dialogue.copy()

            # Found Last User Message
            for i in range(len(dialogue_copy) - 1, -1, -1):
                if dialogue_copy[i]["role"] == "user":
                    # Add Before User Message/no_thinkCommand
                    dialogue_copy[i]["content"] = (
                        "/no_think " + dialogue_copy[i]["content"]
                    )
                    logger.bind(tag=TAG).debug(f"Yesqwen3Model Add/no_thinkCommand")
                    break

            # Use modified dialogue
            dialogue = dialogue_copy

        responses = self.client.chat.completions.create(
            model=self.model_name, messages=dialogue, stream=True
        )
        is_active = True
        # Used to process crosschunkTabs
        buffer = ""

        try:
            for chunk in responses:
                try:
                    delta = (
                        chunk.choices[0].delta
                        if getattr(chunk, "choices", None)
                        else None
                    )
                    content = delta.content if hasattr(delta, "content") else ""

                    if content:
                        # Add content to buffer
                        buffer += content

                        # Handle tags in the buffer zone
                        while "<think>" in buffer and "</think>" in buffer:
                            # Find Full<think></think>Tab and Remove
                            pre = buffer.split("<think>", 1)[0]
                            post = buffer.split("</think>", 1)[1]
                            buffer = pre + post

                        # Address only start labels
                        if "<think>" in buffer:
                            is_active = False
                            buffer = buffer.split("<think>", 1)[0]

                        # Deal with end labels only
                        if "</think>" in buffer:
                            is_active = True
                            buffer = buffer.split("</think>", 1)[1]

                        # If currently active and contained in the buffer zone, output
                        if is_active and buffer:
                            yield buffer
                            buffer = ""  #Empty the buffer zone

                except Exception as e:
                    logger.bind(tag=TAG).error(f"Error processing chunk: {e}")
        finally:
            responses.close()

    def response_with_functions(self, session_id, dialogue, functions=None):
        # Ifqwen3Model, add to user's last message/no_thinkCommand
        if self.is_qwen3:
            # Copy the dialogue list to avoid modifying the original dialogue
            dialogue_copy = dialogue.copy()

            # Found Last User Message
            for i in range(len(dialogue_copy) - 1, -1, -1):
                if dialogue_copy[i]["role"] == "user":
                    # Add Before User Message/no_thinkCommand
                    dialogue_copy[i]["content"] = (
                        "/no_think " + dialogue_copy[i]["content"]
                    )
                    logger.bind(tag=TAG).debug(f"Yesqwen3Model Add/no_thinkCommand")
                    break

            # Use modified dialogue
            dialogue = dialogue_copy

        stream = self.client.chat.completions.create(
            model=self.model_name,
            messages=dialogue,
            stream=True,
            tools=functions,
        )

        is_active = True
        buffer = ""

        try:
            for chunk in stream:
                try:
                    delta = (
                        chunk.choices[0].delta
                        if getattr(chunk, "choices", None)
                        else None
                    )
                    content = delta.content if hasattr(delta, "content") else None
                    tool_calls = (
                        delta.tool_calls if hasattr(delta, "tool_calls") else None
                    )

                    # If it's a tool call, pass it directly.
                    if tool_calls:
                        yield None, tool_calls
                        continue

                    # Processing text contents
                    if content:
                        # Add content to buffer
                        buffer += content

                        # Handle tags in the buffer zone
                        while "<think>" in buffer and "</think>" in buffer:
                            # Find Full<think></think>Tab and Remove
                            pre = buffer.split("<think>", 1)[0]
                            post = buffer.split("</think>", 1)[1]
                            buffer = pre + post

                        # Address only start labels
                        if "<think>" in buffer:
                            is_active = False
                            buffer = buffer.split("<think>", 1)[0]

                        # Deal with end labels only
                        if "</think>" in buffer:
                            is_active = True
                            buffer = buffer.split("</think>", 1)[1]

                        # If currently active and contained in the buffer zone, output
                        if is_active and buffer:
                            yield buffer, None
                            buffer = ""  #Empty the buffer zone
                except Exception as e:
                    logger.bind(tag=TAG).error(f"Error processing function chunk: {e}")
                    continue
        finally:
            stream.close()
