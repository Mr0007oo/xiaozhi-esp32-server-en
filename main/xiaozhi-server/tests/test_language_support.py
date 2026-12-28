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
    DEEPGRAM_FLUX_LANGUAGES,
    deepgram_stt_language_hint,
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



def test_devanagari_language_switch_commands():
    commands = {
        "हिंदी में बोलो": "hi",
        "हिंदी में बात करो": "hi",
        "स्पेनिश में बोलो": "es",
        "फ्रेंच में जवाब दो": "fr",
        "अंग्रेज़ी में बोलो": "en-us",
        "जापानी में बोलो": "ja",
    }
    for command, expected in commands.items():
        assert parse_language_command(command) == ("manual", expected)
    assert parse_language_command("स्वचालित भाषा मोड") == ("auto", None)
    assert parse_language_command("अपने आप भाषा पहचानो") == ("auto", None)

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


def test_deepgram_voice_catalogue_and_provider_scoping():
    assert normalize_voice("flux-ajay-hi", "hi") == "flux-ajay-hi"
    assert normalize_voice("flux-anjali-hi", "hi", provider="deepgram_flux") == "flux-anjali-hi"
    assert normalize_voice("flux-shreya-hi", "hi", provider="kokoro") is None
    assert normalize_voice("af_heart", "en-us", provider="deepgram_flux") is None
    assert normalize_voice("flux-sienna-en", "en-us", provider="deepgram_flux") == "flux-sienna-en"
    assert parse_voice_command("Use Ajay voice") == "flux-ajay-hi"
    assert parse_voice_command("Switch to Anjali voice") == "flux-anjali-hi"
    assert parse_voice_command("Use flux-shreya-hi") == "flux-shreya-hi"
    assert parse_voice_command("Use Sienna voice") == "flux-sienna-en"


def test_deepgram_voice_preference_persists(tmp_path, monkeypatch):
    store = tmp_path / "preferences.json"
    monkeypatch.setenv("XIAOZHI_LANGUAGE_PREFS_FILE", str(store))
    save_device_preference("device-DG", "manual", "Hindi", "flux-shreya-hi")
    assert load_device_preference("device-DG") == {
        "mode": "manual", "language": "hi", "voice": "flux-shreya-hi"
    }


def test_deepgram_flux_voice_catalogue_and_hindi_voice_commands():
    from core.utils.language_support import (
        language_for_voice,
        supported_voice_names,
        voices_for_language,
    )

    assert voices_for_language("Hindi", provider="deepgram_flux")[:3] == (
        "flux-ajay-hi", "flux-anjali-hi", "flux-shreya-hi"
    )
    assert len(DEEPGRAM_FLUX_LANGUAGES) == 47
    assert len(supported_voice_names(provider="deepgram_flux")) == 356
    assert language_for_voice("flux-sienna-en") == "en-us"
    assert parse_voice_command("अंजलि की आवाज़ में बोलो") == "flux-anjali-hi"
    assert parse_voice_command("श्रेया voice लगाओ") == "flux-shreya-hi"


def test_complete_deepgram_flux_catalogue_has_priority_pairs_and_optional_voices():
    voices = supported_voice_names(provider="deepgram_flux")
    assert len(voices) == 356
    assert len(set(voices)) == 356
    assert len(DEEPGRAM_FLUX_LANGUAGES) == 47
    assert sum(item["availability"] == "standard" for item in DEEPGRAM_FLUX_LANGUAGES.values()) == 13
    assert sum(item["availability"] == "early_access" for item in DEEPGRAM_FLUX_LANGUAGES.values()) == 34
    assert voices_for_language("Hindi", provider="deepgram_flux")[:2] == (
        "flux-ajay-hi", "flux-anjali-hi"
    )
    assert "flux-shreya-hi" in voices_for_language("Hindi", provider="deepgram_flux")
    assert voices_for_language("French", provider="deepgram_flux")[:2] == (
        "flux-arnaud-fr", "flux-camille-fr"
    )
    assert voices_for_language("Urdu", provider="deepgram_flux") == (
        "flux-usman-ur", "flux-ambreen-ur"
    )
    assert DEEPGRAM_FLUX_LANGUAGES["yue"]["primary"]["female"] is None
    assert DEEPGRAM_FLUX_LANGUAGES["bg"]["primary"]["male"] is None


def test_deepgram_language_aliases_voice_scoping_and_stt_hints():
    assert normalize_language("Bengali") is None
    assert normalize_language("Bengali", provider="deepgram_flux") == "bn"
    assert normalize_language("Gujarati", provider="deepgram_flux") == "gu"
    assert normalize_language("Marathi", provider="deepgram_flux") == "mr"
    assert normalize_language("Tamil", provider="deepgram_flux") == "ta"
    assert normalize_language("Telugu", provider="deepgram_flux") == "te"
    assert normalize_language("Cantonese", provider="deepgram_flux") == "yue"
    assert normalize_language("Taiwanese Mandarin", provider="deepgram_flux") == "zh-tw"
    assert normalize_language("Portuguese (Portugal)", provider="deepgram_flux") == "pt-pt"
    assert normalize_language("Flemish", provider="deepgram_flux") == "nl-be"
    assert normalize_voice("flux-camille-fr", "French", provider="deepgram_flux") == "flux-camille-fr"
    assert normalize_voice("flux-ajay-hi", "French", provider="deepgram_flux") is None
    assert normalize_voice("flux-warren-en", "British English", provider="deepgram_flux") == "flux-warren-en"
    assert deepgram_stt_language_hint("Chinese") == "zh-CN"
    assert deepgram_stt_language_hint("Cantonese") == "zh-HK"
    assert deepgram_stt_language_hint("Flemish") == "nl-BE"
    assert deepgram_stt_language_hint("Portuguese (Portugal)") == "pt-PT"
    assert deepgram_stt_language_hint("Urdu") is None
    assert parse_language_command("Please speak in Bengali") is None
    assert parse_language_command("Please speak in Bengali", provider="deepgram_flux") == ("manual", "bn")
    assert detect_language("નમસ્તે", provider="deepgram_flux") == "gu"
    assert detect_language("નમસ્તે") == "en-us"


def test_all_deepgram_voice_names_and_ids_are_selectable():
    assert parse_voice_command("Use Arjun voice") == "flux-arjun-hi"
    assert parse_voice_command("Switch to Camille voice") == "flux-camille-fr"
    assert parse_voice_command("Select Solomiya voice") == "flux-solomiya-uk"
    assert parse_voice_command("Use Manlok voice") == "flux-manlok-zh"
    assert parse_voice_command("Use voice flux-ambreen-ur") == "flux-ambreen-ur"
    assert parse_voice_command("Use Shreya voice", provider="deepgram_flux") == "flux-shreya-hi"
    assert parse_voice_command("Use Shreya voice", provider="kokoro") is None
    assert parse_voice_command("Use voice af_sarah", provider="deepgram_flux") is None


def test_deepgram_only_language_preference_persists_without_expanding_kokoro(monkeypatch, tmp_path):
    preference_file = tmp_path / "device-language-preferences.json"
    monkeypatch.setenv("XIAOZHI_LANGUAGE_PREFS_FILE", str(preference_file))

    save_device_preference(
        "device-123",
        "manual",
        "Bengali",
        "flux-shreya-hi",
        provider="deepgram_flux",
    )

    assert load_device_preference("device-123", provider="deepgram_flux") == {
        "mode": "manual",
        "language": "bn",
        "voice": "flux-shreya-hi",
    }
    # Other providers continue to see only their original language catalogue.
    assert load_device_preference("device-123") == {
        "mode": "manual",
        "language": "",
        "voice": "flux-shreya-hi",
    }
