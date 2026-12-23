import asyncio
from unittest.mock import Mock

from core.providers.tts.custom import TTSProvider


def make_provider(url):
    provider = TTSProvider.__new__(TTSProvider)
    provider.params = {
        "input": "{prompt_text}",
        "response_format": "wav",
        "voice": "zf_xiaoxiao",
        "lang_code": "z",
    }
    provider.url = url
    provider.method = "POST"
    provider.headers = {}
    provider.tts_timeout = 15
    provider.current_turn_language = "hi"
    return provider


def test_kokoro_request_uses_language_and_voice_for_current_turn(monkeypatch):
    response = Mock(status_code=200, content=b"wav-data")
    post = Mock(return_value=response)
    monkeypatch.setattr("core.providers.tts.custom.requests.post", post)

    provider = make_provider("https://tts.0007.site/v1/audio/speech")
    result = asyncio.run(provider.text_to_speak("नमस्ते", None))

    assert result == b"wav-data"
    payload = post.call_args.kwargs["json"]
    assert payload["input"] == "नमस्ते"
    assert payload["lang_code"] == "h"
    assert payload["voice"] == "hf_alpha"


def test_non_kokoro_custom_tts_keeps_static_voice_settings(monkeypatch):
    response = Mock(status_code=200, content=b"wav-data")
    post = Mock(return_value=response)
    monkeypatch.setattr("core.providers.tts.custom.requests.post", post)

    provider = make_provider("https://example.invalid/custom-speech")
    asyncio.run(provider.text_to_speak("hello", None))

    payload = post.call_args.kwargs["json"]
    assert payload["lang_code"] == "z"
    assert payload["voice"] == "zf_xiaoxiao"
