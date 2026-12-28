import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from core.handle import receiveAudioHandle


def make_connection():
    conn = SimpleNamespace()
    conn.device_id = "device-1"
    conn.language_preference = {"mode": "auto", "language": ""}
    conn.config = {
        "prompt": "base prompt",
        "TTS": {"custom": {"language": "English"}},
        "selected_module": {"TTS": "custom"},
    }
    conn.logger = Mock()
    conn.introduced_speakers = set()
    conn.need_bind = False
    conn.max_output_size = 0
    conn.client_is_speaking = False
    conn.client_listen_mode = "auto"
    conn.client_ip = "127.0.0.1"
    conn.features = {"emoji": True}
    conn.prompt_manager = Mock()
    conn.prompt_manager.build_enhanced_prompt.return_value = "updated prompt"
    conn.change_system_prompt = Mock()
    conn.tts = Mock()
    conn.executor = Mock()
    conn.chat = Mock()
    conn.headers = Mock()
    conn.sentence_id = None
    conn.client_abort = False
    return conn


@pytest.mark.asyncio
async def test_manual_language_command_works_on_first_voiceprint_turn(monkeypatch):
    conn = make_connection()
    monkeypatch.setattr(
        receiveAudioHandle,
        "load_device_preference",
        lambda _device_id, provider=None: {"mode": "auto", "language": ""},
    )
    save_preference = Mock()
    monkeypatch.setattr(receiveAudioHandle, "save_device_preference", save_preference)
    send_stt = AsyncMock()
    monkeypatch.setattr(receiveAudioHandle, "send_stt_message", send_stt)
    monkeypatch.setattr(receiveAudioHandle, "handle_user_intent", AsyncMock(return_value=False))

    recognized = json.dumps(
        {"speaker": "Alex", "content": "Switch to Hindi please", "language": "english"}
    )
    await receiveAudioHandle.startToChat(conn, recognized)

    assert conn.language_preference == {"mode": "manual", "language": "hi"}
    save_preference.assert_called_once_with("device-1", "manual", "hi")
    assert conn.prompt_manager.build_enhanced_prompt.call_args.kwargs["response_language"] == "Hindi"
    assert conn.prompt_manager.build_enhanced_prompt.call_args.kwargs["language_mode"] == "manual"
    assert conn.tts.set_turn_language.call_args.args[1] == "hi"
    send_stt.assert_awaited_once_with(conn, "Switch to Hindi please")
    conn.executor.submit.assert_called_once()


@pytest.mark.asyncio
async def test_asr_language_metadata_is_used_with_first_speaker_introduction(monkeypatch):
    conn = make_connection()
    monkeypatch.setattr(
        receiveAudioHandle,
        "load_device_preference",
        lambda _device_id, provider=None: {"mode": "auto", "language": ""},
    )
    monkeypatch.setattr(receiveAudioHandle, "save_device_preference", Mock())
    send_stt = AsyncMock()
    monkeypatch.setattr(receiveAudioHandle, "send_stt_message", send_stt)
    monkeypatch.setattr(receiveAudioHandle, "handle_user_intent", AsyncMock(return_value=False))

    recognized = json.dumps(
        {"speaker": "Alex", "content": "bonjour tout le monde", "language": "french"}
    )
    await receiveAudioHandle.startToChat(conn, recognized)

    assert conn.current_turn_language == "fr"
    assert conn.prompt_manager.build_enhanced_prompt.call_args.kwargs["response_language"] == "French"
    assert conn.tts.set_turn_language.call_args.args[1] == "fr"
    send_stt.assert_awaited_once_with(conn, "bonjour tout le monde")
    conn.executor.submit.assert_called_once()


@pytest.mark.asyncio
async def test_voice_command_is_persisted_and_attached_to_turn(monkeypatch):
    conn = make_connection()
    monkeypatch.setattr(
        receiveAudioHandle, "load_device_preference",
        lambda _device_id, provider=None: {"mode": "auto", "language": ""},
    )
    save_preference = Mock()
    monkeypatch.setattr(receiveAudioHandle, "save_device_preference", save_preference)
    monkeypatch.setattr(receiveAudioHandle, "send_stt_message", AsyncMock())
    intent = AsyncMock(return_value=False)
    monkeypatch.setattr(receiveAudioHandle, "handle_user_intent", intent)

    await receiveAudioHandle.startToChat(conn, "Use voice af_sarah")

    assert conn.language_preference["voice"] == "af_sarah"
    save_preference.assert_called_once_with("device-1", "auto", None, "af_sarah")
    assert conn.tts.set_turn_language.call_args.args[2] == "af_sarah"
    intent.assert_not_awaited()


@pytest.mark.asyncio
async def test_manual_deepgram_only_language_sets_correct_response_language(monkeypatch):
    conn = make_connection()
    conn.tts.voice_catalog = "deepgram_flux"
    monkeypatch.setattr(
        receiveAudioHandle,
        "load_device_preference",
        lambda _device_id, provider=None: {"mode": "auto", "language": ""},
    )
    monkeypatch.setattr(receiveAudioHandle, "save_device_preference", Mock())
    monkeypatch.setattr(receiveAudioHandle, "send_stt_message", AsyncMock())
    monkeypatch.setattr(receiveAudioHandle, "handle_user_intent", AsyncMock(return_value=False))

    recognized = json.dumps(
        {"speaker": "Alex", "content": "Speak in Bengali", "language": "english"}
    )
    await receiveAudioHandle.startToChat(conn, recognized)

    assert conn.current_turn_language == "bn"
    assert conn.prompt_manager.build_enhanced_prompt.call_args.kwargs["response_language"] == "Bengali"
    assert conn.tts.set_turn_language.call_args.args[1] == "bn"


@pytest.mark.asyncio
async def test_deepgram_only_languages_do_not_expand_kokoro_support(monkeypatch):
    conn = make_connection()
    conn.tts.voice_catalog = "kokoro"
    monkeypatch.setattr(
        receiveAudioHandle,
        "load_device_preference",
        lambda _device_id, provider=None: {"mode": "auto", "language": ""},
    )
    monkeypatch.setattr(receiveAudioHandle, "save_device_preference", Mock())
    monkeypatch.setattr(receiveAudioHandle, "send_stt_message", AsyncMock())
    monkeypatch.setattr(receiveAudioHandle, "handle_user_intent", AsyncMock(return_value=False))

    recognized = json.dumps(
        {"speaker": "Alex", "content": "Speak in Bengali", "language": "english"}
    )
    await receiveAudioHandle.startToChat(conn, recognized)

    assert conn.current_turn_language == "en-us"
    assert conn.prompt_manager.build_enhanced_prompt.call_args.kwargs["response_language"] == "English"
