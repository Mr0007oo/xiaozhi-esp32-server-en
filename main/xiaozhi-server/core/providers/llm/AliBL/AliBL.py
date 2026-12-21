from config.logger import setup_logging
from http import HTTPStatus
import dashscope
from dashscope import Application
from core.providers.llm.base import LLMProviderBase
from core.utils.util import check_model_key
import time

TAG = __name__
logger = setup_logging()


class LLMProvider(LLMProviderBase):
    def __init__(self, config):
        self.api_key = config["api_key"]
        self.app_id = config["app_id"]
        self.base_url = config.get("base_url")
        self.is_No_prompt = config.get("is_no_prompt")
        self.memory_id = config.get("ali_memory_id")
        self.streaming_chunk_size = config.get("streaming_chunk_size", 3)  #Number of characters returned per flow
        check_model_key("AliBLLLM", self.api_key)

    def response(self, session_id, dialogue):
        # Processdialogue
        if self.is_No_prompt:
            dialogue.pop(0)
            logger.bind(tag=TAG).debug(
                f"【Aliper.APIServices】Processeddialogue: {dialogue}"
            )

        # Construct call parameters
        call_params = {
            "api_key": self.api_key,
            "app_id": self.app_id,
            "session_id": session_id,
            "messages": dialogue,
            # OpenSDKPrototype
            "stream": True,
        }
        if self.memory_id != False:
            # Practice.memoryYes.promptParameters
            prompt = dialogue[-1].get("content")
            call_params["memory_id"] = self.memory_id
            call_params["prompt"] = prompt
            logger.bind(tag=TAG).debug(
                f"【Aliper.APIServices】Processedprompt: {prompt}"
            )

        # Optional Settings CustomiseAPIBase address (if configured in compatible mode)URLIgnored)
        if self.base_url and ("/api/" in self.base_url):
            dashscope.base_http_api_url = self.base_url

        responses = Application.call(**call_params)

        # Fluid processing (SDKYes.stream=Truereturns an iterative object; otherwise returns a single responding object)
        logger.bind(tag=TAG).debug(
            f"【Aliper.APIServices】Construct parameters: {dict(call_params, api_key='***')}"
        )

        last_text = ""
        try:
            for resp in responses:
                if resp.status_code != HTTPStatus.OK:
                    logger.bind(tag=TAG).error(
                        f"code={resp.status_code}, message={resp.message}, see documentation: https://help.aliyun.com/zh/model-studio/developer-reference/error-code"
                    )
                    continue
                current_text = getattr(getattr(resp, "output", None), "text", None)
                if current_text is None:
                    continue
                # SDKStreaming is incremental overlay, calculating differential output
                if len(current_text) >= len(last_text):
                    delta = current_text[len(last_text):]
                else:
                    # Avoid an occasional retreat.
                    delta = current_text
                if delta:
                    yield delta
                last_text = current_text
        except TypeError:
            # Non-flow return (one-time return)
            if responses.status_code != HTTPStatus.OK:
                logger.bind(tag=TAG).error(
                    f"code={responses.status_code}, message={responses.message}, see documentation: https://help.aliyun.com/zh/model-studio/developer-reference/error-code"
                )
                yield "【Aliper.APIService response abnormal."
            else:
                full_text = getattr(getattr(responses, "output", None), "text", "")
                logger.bind(tag=TAG).info(
                    f"【Aliper.APIServices】Full Response Length: {len(full_text)}"
                )
                for i in range(0, len(full_text), self.streaming_chunk_size):
                    chunk = full_text[i:i + self.streaming_chunk_size]
                    if chunk:
                        yield chunk

    def response_with_functions(self, session_id, dialogue, functions=None):
        # Alibri is not supporting the original. function call.To be compatible, back to normal text stream output.
        # Upper level will press (content, tool_calls) Form consumption, always back here. (token, None)
        logger.bind(tag=TAG).warning(
            "Aliper's unrealized. function call, Reverted to pure text stream output"
        )
        for token in self.response(session_id, dialogue):
            yield token, None
