import json
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import pytest

from core.providers.asr.deepgram_flux import ASRProvider


class FakeWebSocket:
    def __init__(self):
        self.sent = []

    async def send(self, payload):
        self.sent.append(payload)


def make_provider(tmp_path):
    return ASRProvider(
        {
            "api_key": "test-key",
            "model": "flux-general-multi-v1.5",
            "sample_rate": 16000,
            "output_dir": str(tmp_path),
        },
        True,
    )


def test_flux_stt_uses_multilingual_model_and_manual_hints(tmp_path):
    provider = make_provider(tmp_path)
    conn = SimpleNamespace(
        language_preference={"mode": "manual", "language": "Hindi"}
    )
    assert provider._desired_language_hints(conn) == ["hi"]
    query = parse_qs(urlparse(provider._build_url()).query)
    assert query["model"] == ["flux-general-multi-v1.5"]
    assert query["encoding"] == ["linear16"]
    assert query["sample_rate"] == ["16000"]
    assert "language_hint" not in query


def test_flux_stt_auto_mode_leaves_language_hints_empty(tmp_path):
    provider = make_provider(tmp_path)
    conn = SimpleNamespace(language_preference={"mode": "auto", "language": ""})
    assert provider._desired_language_hints(conn) == []


@pytest.mark.asyncio
async def test_flux_stt_live_language_switch_is_serialized(tmp_path):
    provider = make_provider(tmp_path)
    socket = FakeWebSocket()
    provider.asr_ws = socket
    provider._active_language_hints = []
    conn = SimpleNamespace(
        language_preference={"mode": "manual", "language": "Hindi"}
    )

    await provider._apply_language_hints(conn)
    assert json.loads(socket.sent[-1]) == {
        "type": "Configure",
        "language_hints": ["hi"],
    }
    assert provider._pending_language_hints == ["hi"]

    conn.language_preference = {"mode": "manual", "language": "English"}
    await provider._apply_language_hints(conn)
    assert len(socket.sent) == 1

    provider._active_language_hints = ["hi"]
    provider._pending_language_hints = None
    await provider._apply_language_hints(conn)
    assert json.loads(socket.sent[-1]) == {
        "type": "Configure",
        "language_hints": ["en"],
    }


@pytest.mark.asyncio
async def test_flux_stt_keeps_turn_audio_while_base_buffer_trims_silence(
    tmp_path, monkeypatch
):
    provider = make_provider(tmp_path)
    socket = FakeWebSocket()
    provider.asr_ws = socket
    provider._active_language_hints = []
    async def no_configure(_conn):
        return None
    monkeypatch.setattr(provider, "_apply_language_hints", no_configure)

    conn = SimpleNamespace(
        client_listen_mode="manual",
        client_have_voice=True,
        language_preference={"mode": "auto", "language": ""},
        asr_audio=[],
    )
    await provider.receive_audio(conn, b"speech-frame", True)
    conn.client_listen_mode = "auto"
    conn.client_have_voice = False
    await provider.receive_audio(conn, b"silence-frame", False)

    assert provider._turn_audio == [b"speech-frame", b"silence-frame"]
    assert socket.sent == [b"speech-frame", b"silence-frame"]
