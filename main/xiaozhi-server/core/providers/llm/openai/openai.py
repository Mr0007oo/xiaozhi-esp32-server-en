import httpx
import openai
from openai.types import CompletionUsage
from config.logger import setup_logging
from core.utils.util import check_model_key
from core.providers.llm.base import LLMProviderBase
from urllib.parse import urlparse

TAG = __name__
logger = setup_logging()

# Platform domain names and their corresponding parameters need to be disabled for thinking mode (default closure of thinking mode)
THINKING_DISABLED_DOMAINS = {
    "aliyuncs.com": {"enable_thinking": False},
    "deepseek.com": {"thinking": {"type": "disabled"}},
    "bigmodel.cn": {"thinking": {"type": "disabled"}},
    "moonshot.cn": {"thinking": {"type": "disabled"}},
    "volces.com": {"thinking": {"type": "disabled"}},
    "modelarts-maas.com": {"thinking": {"type": "disabled"}},
}

# Model name waiver for domain name rules: Forced thinking model does not accept input of this parameter(Like MaaS glm-5.3 Pass thinking Yeah. 400)
THINKING_DISABLED_MODEL_EXCLUSIONS = {
    "modelarts-maas.com": ("glm-5.3",),
}


class LLMProvider(LLMProviderBase):
    supports_cancel_check = True

    def __init__(self, config):
        self.model_name = config.get("model_name")
        # Optional instance-level thinking intensity: off/disabled/none/disable | low/medium/high | Empty/Other=Default by domain name
        self.thinking_mode = str(config.get("thinking") or "").strip().lower()
        self.api_key = config.get("api_key")
        # Optional: From the back. chat_template_kwargs(For vLLM/SGLang Wait for the hosting. OpenAI Compatible backend use)
        chat_template_kwargs = config.get("chat_template_kwargs")
        if chat_template_kwargs and not isinstance(chat_template_kwargs, dict):
            logger.bind(tag=TAG).warning(
                f"chat_template_kwargs Configure Format Error, should be a key object, Ignored: {chat_template_kwargs!r}")
            chat_template_kwargs = None
        self.chat_template_kwargs = chat_template_kwargs or {}
        if "base_url" in config:
            self.base_url = config.get("base_url")
        else:
            self.base_url = config.get("url")
        
        timeout_config = config.get("timeout")
        if isinstance(timeout_config, dict):
            # Timeout Configuration for Particle Size
            custom_timeout = httpx.Timeout(
                pool=timeout_config.get("pool", 2.0),
                connect=timeout_config.get("connect", 3.0),
                write=timeout_config.get("write", 5.0),
                read=timeout_config.get("read", 60.0)
            )
        elif isinstance(timeout_config, (int, float)) and timeout_config > 0:
            # Compatible old single timeout configuration (integer or floating point)
            custom_timeout = httpx.Timeout(timeout_config)
        else:
            # No configuration or configuration invalid, use default
            custom_timeout = httpx.Timeout(300)

        param_defaults = {
            "max_tokens": int,
            "temperature": lambda x: round(float(x), 1),
            "top_p": lambda x: round(float(x), 1),
            "frequency_penalty": lambda x: round(float(x), 1),
        }

        for param, converter in param_defaults.items():
            value = config.get(param)
            try:
                setattr(
                    self,
                    param,
                    converter(value) if value not in (None, "") else None,
                )
            except (ValueError, TypeError):
                setattr(self, param, None)

        logger.debug(
            f"Intentional recognition parameter initialization: {self.temperature}, {self.max_tokens}, {self.top_p}, {self.frequency_penalty}"
        )

        model_key_msg = check_model_key("LLM", self.api_key)
        if model_key_msg:
            logger.bind(tag=TAG).error(model_key_msg)
        self.client = openai.OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=custom_timeout)

    @staticmethod
    def normalize_dialogue(dialogue):
        """Autofix dialogue Missing content Message"""
        for msg in dialogue:
            if "role" in msg and "content" not in msg:
                msg["content"] = ""
        return dialogue

    def _apply_thinking_disabled(self, request_params: dict):
        """Think mode control: Example Configuration(thinking)Priority, Default table by domain name"""
        mode = getattr(self, "thinking_mode", "")
        if mode in ("keep", "passthrough", "default"):
            # No intervention: No hair. thinking And don't check domain names.(Applies to forced thinking/Model to reject this parameter, Like MaaS glm-5.3)
            return
        if mode in ("off", "disabled", "none", "disable"):
            request_params.setdefault("extra_body", {}).update({"thinking": {"type": "disabled"}})
            logger.bind(tag=TAG).info("Think strength.=off: Think mode disabled(Example Configuration)")
            return
        if mode in ("low", "medium", "high"):
            request_params.setdefault("extra_body", {}).update(
                {"reasoning_effort": mode, "thinking": {"type": "enabled"}})
            logger.bind(tag=TAG).info(f"Think strength.={mode}: reasoning_effort Set(Example Configuration)")
            return
        parsed_url = urlparse(self.base_url)
        domain = parsed_url.netloc
        model_name = (self.model_name or "").lower()
        for disabled_domain, params in THINKING_DISABLED_DOMAINS.items():
            if disabled_domain not in domain:
                continue
            exclusions = THINKING_DISABLED_MODEL_EXCLUSIONS.get(disabled_domain, ())
            if any(ex in model_name for ex in exclusions):
                logger.bind(tag=TAG).info(
                    f"Domain Name {domain} It's against the rules of thought., But the model. {self.model_name} Forced thinking and rejecting the parameter, Skip Injection")
                break
            request_params.setdefault("extra_body", {}).update(params)
            logger.bind(tag=TAG).info(f"Domain Name {domain} Disable think mode, Parameters: {params}")
            break

    def _apply_chat_template_kwargs(self, request_params: dict):
        """Passage chat_template_kwargs Present. extra_body(Only vLLM/SGLang Wait for the hosting. OpenAI Compatible backend recognition, The cloud service will ignore)"""
        if self.chat_template_kwargs:
            request_params.setdefault("extra_body", {})["chat_template_kwargs"] = self.chat_template_kwargs

    def response(self, session_id, dialogue, **kwargs):
        cancel_check = kwargs.get("cancel_check", lambda: False)
        if cancel_check():
            return
        dialogue = self.normalize_dialogue(dialogue)

        request_params = {
            "model": self.model_name,
            "messages": dialogue,
            "stream": True,
        }

        # Add optional parameters only when they are not None and peer forwarding is enabled
        optional_params = {
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "top_p": kwargs.get("top_p", self.top_p),
            "frequency_penalty": kwargs.get("frequency_penalty", self.frequency_penalty),
        }

        for key, value in optional_params.items():
            if value is not None:
                request_params[key] = value

        # Disable think mode
        self._apply_thinking_disabled(request_params)
        self._apply_chat_template_kwargs(request_params)

        responses = self.client.chat.completions.create(**request_params)

        is_active = True
        try:            
            for chunk in responses:
                if cancel_check():
                    break
                try:
                    delta = chunk.choices[0].delta if getattr(chunk, "choices", None) else None
                    content = getattr(delta, "content", "") if delta else ""
                except IndexError:
                    content = ""
                if content:
                    if "<think>" in content:
                        is_active = False
                        content = content.split("<think>")[0]
                    if "</think>" in content:
                        is_active = True
                        content = content.split("</think>")[-1]
                    if is_active:
                        yield content
        finally:
            responses.close()

    def response_with_functions(self, session_id, dialogue, functions=None, **kwargs):
        cancel_check = kwargs.get("cancel_check", lambda: False)
        if cancel_check():
            return
        dialogue = self.normalize_dialogue(dialogue)

        request_params = {
            "model": self.model_name,
            "messages": dialogue,
            "stream": True,
            "tools": functions,
        }

        optional_params = {
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "top_p": kwargs.get("top_p", self.top_p),
            "frequency_penalty": kwargs.get("frequency_penalty", self.frequency_penalty),
        }

        for key, value in optional_params.items():
            if value is not None:
                request_params[key] = value

        # Disable think mode
        self._apply_thinking_disabled(request_params)
        self._apply_chat_template_kwargs(request_params)

        stream = self.client.chat.completions.create(**request_params)

        try:
            for chunk in stream:
                if cancel_check():
                    break
                if getattr(chunk, "choices", None):
                    delta = chunk.choices[0].delta
                    content = getattr(delta, "content", "")
                    tool_calls = getattr(delta, "tool_calls", None)
                    yield content, tool_calls
                elif isinstance(getattr(chunk, "usage", None), CompletionUsage):
                    usage_info = getattr(chunk, "usage", None)
                    logger.bind(tag=TAG).info(
                        f"Token Consumption: Enter {getattr(usage_info, 'prompt_tokens', 'Unknown')}, "
                        f"Output {getattr(usage_info, 'completion_tokens', 'Unknown')}, "
                        f"Total {getattr(usage_info, 'total_tokens', 'Unknown')}"
                    )
        finally:
            stream.close()
