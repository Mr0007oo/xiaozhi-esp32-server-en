from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core.providers.asr.openai import ASRProvider


@pytest.mark.asyncio
async def test_whisper_verbose_json_preserves_detected_language(tmp_path):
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
    response = Mock(
        status_code=200,
        text='{"text":"hola mundo","language":"spanish"}',
    )
    response.json.return_value = {"text": "hola mundo", "language": "spanish"}

    with patch("core.providers.asr.openai.requests.post", return_value=response) as request:
        result, _ = await provider.speech_to_text(
            [], "test-session", SimpleNamespace(file_path=str(audio_file))
        )

    assert request.call_args.kwargs["data"]["response_format"] == "verbose_json"
    assert result == {"content": "hola mundo", "language": "spanish"}


@pytest.mark.asyncio
async def test_unsupported_verbose_json_retries_without_response_format(tmp_path):
    audio_file = tmp_path / "sample.wav"
    audio_file.write_bytes(b"RIFF-test")
    provider = ASRProvider(
        {
            "api_key": "test-key",
            "base_url": "https://example.test/transcriptions",
            "model_name": "whisper-compatible",
            "output_dir": str(tmp_path),
        },
        delete_audio_file=True,
    )
    rejected = Mock(status_code=400, text="response_format verbose_json is unsupported")
    accepted = Mock(status_code=200, text='{"text":"hello"}')
    accepted.json.return_value = {"text": "hello"}
    calls = []

    def fake_post(url, files, data, headers):
        calls.append((data.copy(), files["file"].read()))
        return rejected if len(calls) == 1 else accepted

    with patch("core.providers.asr.openai.requests.post", side_effect=fake_post):
        result, _ = await provider.speech_to_text(
            [], "test-session", SimpleNamespace(file_path=str(audio_file))
        )

    assert len(calls) == 2
    assert calls[0][0]["response_format"] == "verbose_json"
    assert "response_format" not in calls[1][0]
    assert calls[0][1] == b"RIFF-test"
    assert calls[1][1] == b"RIFF-test"
    assert result == "hello"
