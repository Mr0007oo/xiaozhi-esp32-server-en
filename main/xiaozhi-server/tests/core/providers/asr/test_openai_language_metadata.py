import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core.providers.asr.openai import ASRProvider


@pytest.mark.asyncio
async def test_whisper_requests_verbose_json_and_preserves_language(tmp_path):
    audio_file = tmp_path / "sample.wav"
    audio_file.write_bytes(b"RIFF-test")
    provider = ASRProvider(
        {
            "api_key": "test-key",
            "base_url": "https://api.groq.com/openai/v1/audio/transcriptions",
            "model_name": "whisper-large-v3",
            "output_dir": str(tmp_path),
        },
        delete_audio_file=True,
    )
    response = Mock(status_code=200)
    response.json.return_value = {"text": "hola mundo", "language": "spanish"}

    with patch("core.providers.asr.openai.requests.post", return_value=response) as request:
        result, _ = await provider.speech_to_text(
            [], "test-session", SimpleNamespace(file_path=str(audio_file))
        )

    assert request.call_args.kwargs["data"]["response_format"] == "verbose_json"
    parsed = json.loads(result)
    assert parsed == {"content": "hola mundo", "language": "spanish"}


@pytest.mark.asyncio
async def test_explicit_asr_response_format_is_preserved(tmp_path):
    audio_file = tmp_path / "sample.wav"
    audio_file.write_bytes(b"RIFF-test")
    provider = ASRProvider(
        {
            "api_key": "test-key",
            "base_url": "https://example.test/transcriptions",
            "model_name": "whisper-compatible",
            "response_format": "json",
            "output_dir": str(tmp_path),
        },
        delete_audio_file=True,
    )
    response = Mock(status_code=200)
    response.json.return_value = {"text": "hello"}

    with patch("core.providers.asr.openai.requests.post", return_value=response) as request:
        result, _ = await provider.speech_to_text(
            [], "test-session", SimpleNamespace(file_path=str(audio_file))
        )

    assert request.call_args.kwargs["data"]["response_format"] == "json"
    assert result == "hello"
