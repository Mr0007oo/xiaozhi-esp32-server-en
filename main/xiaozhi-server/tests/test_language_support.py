import json

from core.utils.language_support import (
    detect_language,
    load_device_preference,
    normalize_language,
    parse_language_command,
    profile_for_language,
    save_device_preference,
    supported_language_names,
    KOKORO_VOICES,
    language_for_voice,
    normalize_voice,
    parse_voice_command,
    supported_voice_names,
    voices_for_language,
)


def test_all_verified_kokoro_languages_have_voice_profiles():
    assert len(supported_language_names()) == 9
    assert profile_for_language("Hindi")["lang_code"] == "h"
    assert profile_for_language("British English")["voice"] == "bf_emma"
    assert profile_for_language("pt-BR")["lang_code"] == "p"


def test_asr_language_metadata_takes_precedence():
    assert detect_language("hello", "hi-IN") == "hi"
    assert detect_language("bonjour", "fr") == "fr"


def test_script_and_lexical_detection():
    assert detect_language("नमस्ते, आप कैसे हैं?") == "hi"
    assert detect_language("こんにちは") == "ja"
    assert detect_language("你好") == "zh"
    assert detect_language("hola, gracias") == "es"
    assert detect_language("bonjour, merci") == "fr"
    assert detect_language("ciao, grazie") == "it"
    assert detect_language("olá, obrigado") == "pt-br"
    assert detect_language("Bonjour, comment allez-vous?") == "fr"
    assert detect_language("Merci!") == "fr"
    assert detect_language("Hola, ¿cómo estás?") == "es"
    assert detect_language("Gracias!") == "es"
    assert detect_language("Ciao, come stai?") == "it"
    assert detect_language("Olá, tudo bem?") == "pt-br"
    assert detect_language("s'il vous plaît, merci!") == "fr"


def test_language_switch_commands():
    assert parse_language_command("Please speak in Hindi") == ("manual", "hi")
    assert parse_language_command("Can you speak Hindi?") == ("manual", "hi")
    assert parse_language_command("Answer me in French") == ("manual", "fr")
    assert parse_language_command("Switch to French") == ("manual", "fr")
    assert parse_language_command("Switch to Hindi please") == ("manual", "hi")
    commands = {
        "Switch to English": "en-us",
        "Switch to British English": "en-gb",
        "Can you speak Spanish?": "es",
        "Answer in French": "fr",
        "Please speak in Hindi": "hi",
        "Reply in Italian": "it",
        "Speak Japanese": "ja",
        "Switch to Portuguese": "pt-br",
        "Switch to Mandarin": "zh",
    }
    for command, expected in commands.items():
        assert parse_language_command(command) == ("manual", expected)
    assert parse_language_command("Hindi mein baat karo") == ("manual", "hi")
    assert parse_language_command("switch to automatic") == ("auto", None)
    assert parse_language_command("What does automatic mode do?") is None
    assert normalize_language("English") == "en-us"
    assert normalize_language("en") == "en-us"
    assert normalize_language("eng") == "en-us"
    assert normalize_language("pt") == "pt-br"
    assert detect_language("hello", "english") == "en-us"


def test_preferences_are_persistent_and_isolated_per_device(tmp_path, monkeypatch):
    store = tmp_path / "preferences.json"
    monkeypatch.setenv("XIAOZHI_LANGUAGE_PREFS_FILE", str(store))

    save_device_preference("device-A", "manual", "Hindi")
    save_device_preference("device-B", "manual", "French")

    assert load_device_preference("device-A") == {"mode": "manual", "language": "hi"}
    assert load_device_preference("device-B") == {"mode": "manual", "language": "fr"}
    assert load_device_preference("device-C") == {"mode": "auto", "language": ""}
    assert json.loads(store.read_text(encoding="utf-8"))["device-A"]["language"] == "hi"

    save_device_preference("device-A", "auto")
    assert load_device_preference("device-A") == {"mode": "auto", "language": ""}
    assert load_device_preference("device-B") == {"mode": "manual", "language": "fr"}


def test_verified_kokoro_catalogue_contains_72_unique_voices():
    voices = supported_voice_names()
    assert len(voices) == 72
    assert len(set(voices)) == 72
    assert sum(len(items) for items in KOKORO_VOICES.values()) == 72
    assert len(voices_for_language("English")) == 33
    assert len(voices_for_language("British English")) == 13
    assert len(voices_for_language("Hindi")) == 4


def test_voice_validation_and_language_mapping():
    assert normalize_voice("AF_HEART", "en-us") == "af_heart"
    assert normalize_voice("bf_emma", "en-us") is None
    assert normalize_voice("unknown_voice") is None
    assert language_for_voice("zf_xiaoxiao") == "zh"


def test_voice_command_requires_a_known_explicit_voice_id():
    assert parse_voice_command("Use voice af_heart") == "af_heart"
    assert parse_voice_command("select Kokoro voice bf_emma") == "bf_emma"
    assert parse_voice_command("switch to voice zf_xiaoxiao") == "zf_xiaoxiao"
    assert parse_voice_command("use voice imaginary_voice") is None


def test_voice_preference_persists_and_isolated_per_device(tmp_path, monkeypatch):
    store = tmp_path / "preferences.json"
    monkeypatch.setenv("XIAOZHI_LANGUAGE_PREFS_FILE", str(store))

    save_device_preference("device-A", "auto", voice="af_heart")
    save_device_preference("device-B", "auto", voice="bf_emma")

    assert load_device_preference("device-A")["voice"] == "af_heart"
    assert load_device_preference("device-B")["voice"] == "bf_emma"
    assert "voice" not in load_device_preference("device-C")
    # Updating language mode must retain the existing voice.
    save_device_preference("device-A", "manual", "Hindi")
    assert load_device_preference("device-A") == {
        "mode": "manual", "language": "hi", "voice": "af_heart"
    }
