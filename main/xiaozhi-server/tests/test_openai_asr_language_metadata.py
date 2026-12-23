from types import SimpleNamespace
from unittest.mock import Mock

from core.providers.asr.openai import ASRProvider


def test_verbose_json_preserves_detected_language(tmp_path, monkeypatch):
    audio_path = tmp_path / "speech.wav"
    audio_path.write_bytes(b"wav-audio")
    provider = ASRProvider.__new__(ASRProvider)
    provider.api_key = "test-key"
    provider.api_url = "https://api.groq.com/openai/v1/audio/transcriptions"
    provider.model = "whisper-large-v3-turbo"
    provider.response_format = "verbose_json"
    provider.delete_audio_file = True

    response = Mock(
        status_code=200,
        text='{"text":"bonjour","language":"french"}',
    )
    response.json.return_value = {"text": "bonjour", "language": "french"}
    post = Mock(return_value=response)
    monkeypatch.setattr("core.providers.asr.openai.requests.post", post)

    import asyncio

    result, returned_path = asyncio.run(
        provider.speech_to_text(
            [],
            "session-1",
            SimpleNamespace(file_path=str(audio_path)),
        )
    )

    assert result == {"content": "bonjour", "language": "french"}
    assert returned_path == str(audio_path)
    assert post.call_args.kwargs["data"]["response_format"] == "verbose_json"


def test_verbose_json_unsupported_endpoint_retries_plain_json(tmp_path, monkeypatch):
    audio_path = tmp_path / "speech.wav"
    audio_path.write_bytes(b"wav-audio")
    provider = ASRProvider.__new__(ASRProvider)
    provider.api_key = "test-key"
    provider.api_url = "https://example.invalid/v1/audio/transcriptions"
    provider.model = "whisper-compatible"
    provider.response_format = "verbose_json"
    provider.delete_audio_file = True

    rejected = Mock(status_code=400, text="response_format verbose_json is unsupported")
    accepted = Mock(status_code=200, text='{"text":"hello"}')
    accepted.json.return_value = {"text": "hello"}
    calls = []

    def fake_post(url, files, data, headers):
        calls.append((data.copy(), files["file"].read()))
        return rejected if len(calls) == 1 else accepted

    monkeypatch.setattr("core.providers.asr.openai.requests.post", fake_post)

    import asyncio

    result, _ = asyncio.run(
        provider.speech_to_text(
            [],
            "session-2",
            SimpleNamespace(file_path=str(audio_path)),
        )
    )

    assert result == "hello"
    assert calls[0][0]["response_format"] == "verbose_json"
    assert "response_format" not in calls[1][0]
    assert calls[0][1] == b"wav-audio"
    assert calls[1][1] == b"wav-audio"
