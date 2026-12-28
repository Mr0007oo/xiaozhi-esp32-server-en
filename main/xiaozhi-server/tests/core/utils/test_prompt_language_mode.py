from types import SimpleNamespace
from unittest.mock import Mock

from core.utils.prompt_manager import PromptManager


class EmptyCache:
    def get(self, *_args, **_kwargs):
        return None

    def set(self, *_args, **_kwargs):
        return None


def test_prompt_render_receives_active_language_mode_without_duplicate_kwargs():
    manager = object.__new__(PromptManager)
    manager.base_prompt_template = "{{ language }}|{{ language_mode }}|{{ supported_languages }}"
    manager.config = {"TTS": {}, "selected_module": {}}
    manager.cache_manager = EmptyCache()
    manager.CacheType = SimpleNamespace(DEVICE_PROMPT="device")
    manager.context_data = {}
    manager.logger = Mock()
    manager._get_current_time_info = lambda: ("2026-12-23", "Wednesday", "")

    result = manager.build_enhanced_prompt(
        "Base prompt",
        "device-123",
        response_language="Hindi",
        language_mode="manual",
    )

    assert result.startswith("Hindi|manual|")
    assert "American English" in result
    assert "Chinese (Mandarin)" in result


def test_prompt_catalogue_includes_all_kokoro_voice_ids():
    from core.utils.language_support import supported_voice_names

    manager = object.__new__(PromptManager)
    manager.base_prompt_template = "{{ supported_languages }}"
    manager.config = {"TTS": {}, "selected_module": {}}
    manager.cache_manager = EmptyCache()
    manager.CacheType = SimpleNamespace(DEVICE_PROMPT="device")
    manager.context_data = {}
    manager.logger = Mock()
    manager._get_current_time_info = lambda: ("2026-12-23", "Wednesday", "")

    result = manager.build_enhanced_prompt("Base prompt", "device-123")
    assert "American English:" in result
    assert "Hindi:" in result
    assert "af_heart" in result
    assert "hf_alpha" in result
    assert all(voice in result for voice in supported_voice_names())


def test_prompt_uses_deepgram_voice_catalogue_when_flux_tts_is_selected():
    manager = object.__new__(PromptManager)
    manager.base_prompt_template = "{{ supported_languages }}"
    manager.config = {
        "selected_module": {"TTS": "TTS_DeepgramFlux"},
        "TTS": {
            "TTS_DeepgramFlux": {"type": "deepgram_flux"}
        },
    }
    manager.cache_manager = EmptyCache()
    manager.CacheType = SimpleNamespace(DEVICE_PROMPT="device")
    manager.context_data = {}
    manager.logger = Mock()
    manager._get_current_time_info = lambda: ("2026-12-28", "Monday", "")

    result = manager.build_enhanced_prompt("Base prompt", "device-123")
    assert "Hindi: male Ajay, female Anjali" in result
    assert "optional voices" in result
    assert "English: male Jordan, female Sienna" in result
    assert "af_heart" not in result
