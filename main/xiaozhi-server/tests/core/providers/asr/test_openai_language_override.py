from unittest.mock import Mock, patch

import pytest

from core.providers.asr.openai import ASRProvider


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("selected_language", "expected_whisper_code"),
    [("hi", "hi"), ("es", "es"), ("pt-br", "pt"), ("en-gb", "en")],
)
async def test_groq_whisper_receives_per_turn_language_hint(
    tmp_path, selected_language, expected_whisper_code
):
    provider = ASRProvider(
        {
            "api_key": "test-key-not-used",
            "base_url": "https://api.groq.com/openai/v1/audio/transcriptions",
            "model_name": "whisper-large-v3-turbo",
            "output_dir": str(tmp_path),
            "response_format": "verbose_json",
        },
        delete_audio_file=True,
    )
    response = Mock(
        status_code=200,
        text='{"text":"recognized","language":"en"}',
    )
    response.json.return_value = {"text": "recognized", "language": "en"}

    with patch(
        "core.providers.asr.openai.requests.post", return_value=response
    ) as request:
        result, _ = await provider.speech_to_text_wrapper(
            [b"\\x00\\x00" * 16000], "test-session",
            language_override=selected_language,
        )

    assert result == {"content": "recognized", "language": "en"}
    assert request.call_args.kwargs["data"]["language"] == expected_whisper_code


@pytest.mark.asyncio
async def test_groq_whisper_keeps_auto_detection_without_manual_override(tmp_path):
    provider = ASRProvider(
        {
            "api_key": "test-key-not-used",
            "base_url": "https://api.groq.com/openai/v1/audio/transcriptions",
            "model_name": "whisper-large-v3-turbo",
            "output_dir": str(tmp_path),
            "response_format": "verbose_json",
        },
        delete_audio_file=True,
    )
    response = Mock(status_code=200, text='{"text":"hello","language":"en"}')
    response.json.return_value = {"text": "hello", "language": "en"}

    with patch(
        "core.providers.asr.openai.requests.post", return_value=response
    ) as request:
        await provider.speech_to_text_wrapper(
            [b"\\x00\\x00" * 16000], "test-session", language_override=None
        )

    assert "language" not in request.call_args.kwargs["data"]
