from unittest.mock import Mock, patch

import pytest

from core.providers.tts.custom import TTSProvider


@pytest.mark.asyncio
async def test_kokoro_custom_tts_uses_language_for_current_turn():
    provider = TTSProvider(
        {
            "url": "http://kokoro-tts-cpu:8880/v1/audio/speech",
            "method": "POST",
            "format": "wav",
            "params": {
                "input": "{prompt_text}",
                "response_format": "wav",
                "voice": "af_heart",
                "lang_code": "a",
            },
        },
        delete_audio_file=True,
    )
    provider.current_turn_language = "hi"
    response = Mock(status_code=200, content=b"wav-audio")

    with patch("core.providers.tts.custom.requests.post", return_value=response) as request:
        audio = await provider.text_to_speak("नमस्ते", None)

    assert audio == b"wav-audio"
    payload = request.call_args.kwargs["json"]
    assert payload["input"] == "नमस्ते"
    assert payload["lang_code"] == "h"
    assert payload["voice"] == "hf_alpha"


@pytest.mark.asyncio
async def test_non_kokoro_custom_tts_keeps_original_request_parameters():
    provider = TTSProvider(
        {
            "url": "https://example.test/tts",
            "method": "POST",
            "format": "wav",
            "params": {"text": "{prompt_text}"},
        },
        delete_audio_file=True,
    )
    provider.current_turn_language = "hi"
    response = Mock(status_code=200, content=b"wav-audio")

    with patch("core.providers.tts.custom.requests.post", return_value=response) as request:
        await provider.text_to_speak("hello", None)

    payload = request.call_args.kwargs["json"]
    assert payload == {"text": "hello"}
