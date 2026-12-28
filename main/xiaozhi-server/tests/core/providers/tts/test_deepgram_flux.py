import io
import wave

from core.providers.tts.deepgram_flux import TTSProvider


def make_provider(tmp_path):
    return TTSProvider(
        {
            "api_key": "test-key",
            "model": "flux-sienna-en",
            "default_hindi_voice": "flux-ajay-hi",
            "default_english_voice": "flux-sienna-en",
            "sample_rate": 16000,
            "speed": 1.0,
            "output_dir": str(tmp_path),
        },
        True,
    )


def test_flux_tts_selects_hindi_and_american_english_voices(tmp_path):
    provider = make_provider(tmp_path)
    provider.current_turn_language = "hi"
    provider.current_turn_voice = "flux-anjali-hi"
    assert provider._voice_for_turn() == "flux-anjali-hi"

    provider.current_turn_language = "en-us"
    provider.current_turn_voice = "flux-jordan-en"
    assert provider._voice_for_turn() == "flux-jordan-en"


def test_flux_tts_falls_back_to_configured_voice_for_wrong_catalogue(tmp_path):
    provider = make_provider(tmp_path)
    provider.current_turn_language = "hi"
    provider.current_turn_voice = "af_heart"
    assert provider._voice_for_turn() == "flux-ajay-hi"

    provider.current_turn_language = "en-us"
    provider.current_turn_voice = "flux-ajay-hi"
    assert provider._voice_for_turn() == "flux-sienna-en"


def test_flux_tts_pcm_is_wrapped_as_16khz_mono_wav(tmp_path):
    provider = make_provider(tmp_path)
    audio = provider._pcm_to_wav(b"\x00\x00" * 320)
    with wave.open(io.BytesIO(audio), "rb") as wav_file:
        assert wav_file.getframerate() == 16000
        assert wav_file.getnchannels() == 1
        assert wav_file.getsampwidth() == 2
        assert wav_file.getnframes() == 320


def test_flux_tts_selects_primary_and_optional_voices_for_all_languages(tmp_path):
    provider = make_provider(tmp_path)
    provider.current_turn_language = "French"
    assert provider._voice_for_turn() == "flux-arnaud-fr"
    provider.current_turn_voice = "flux-chloe-fr"
    assert provider._voice_for_turn() == "flux-chloe-fr"

    provider.current_turn_language = "Bengali"
    provider.current_turn_voice = None
    assert provider._voice_for_turn() == "flux-mamun-bn"

    provider.current_turn_language = "Urdu"
    assert provider._voice_for_turn() == "flux-usman-ur"

    provider.current_turn_language = "British English"
    assert provider._voice_for_turn() == "flux-warren-en"

    from core.utils.deepgram_flux_catalogue import DEEPGRAM_DEFAULT_VOICES
    for language, default_voice in DEEPGRAM_DEFAULT_VOICES.items():
        provider.current_turn_language = language
        provider.current_turn_voice = None
        assert provider._voice_for_turn() == default_voice, language
