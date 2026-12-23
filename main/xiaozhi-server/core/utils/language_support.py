"""Per-device response-language preferences and Kokoro voice mapping.

The JSON preference file is intended to live under the server's persistent data
volume. Each device ID has an independent record; no process-global language
selection is shared between conversations.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from pathlib import Path
from typing import Any

LANGUAGE_PROFILES = {
    "en-us": {"name": "American English", "prompt_name": "English", "lang_code": "a", "voice": "af_heart"},
    "en-gb": {"name": "British English", "prompt_name": "British English", "lang_code": "b", "voice": "bf_emma"},
    "es": {"name": "Spanish", "prompt_name": "Spanish", "lang_code": "e", "voice": "ef_dora"},
    "fr": {"name": "French", "prompt_name": "French", "lang_code": "f", "voice": "ff_siwis"},
    "hi": {"name": "Hindi", "prompt_name": "Hindi", "lang_code": "h", "voice": "hf_alpha"},
    "it": {"name": "Italian", "prompt_name": "Italian", "lang_code": "i", "voice": "if_sara"},
    "ja": {"name": "Japanese", "prompt_name": "Japanese", "lang_code": "j", "voice": "jf_alpha"},
    "pt-br": {"name": "Brazilian Portuguese", "prompt_name": "Brazilian Portuguese", "lang_code": "p", "voice": "pf_dora"},
    "zh": {"name": "Chinese (Mandarin)", "prompt_name": "Chinese", "lang_code": "z", "voice": "zf_xiaobei"},
}


# Verified against the running Kokoro /v1/audio/voices endpoint. These are
# voice IDs, not language names; several voices can share one language family.
KOKORO_VOICES = {
    "a": (
        "af_alloy", "af_amelia_inno", "af_aoede", "af_bella", "af_goodall_inno",
        "af_heart", "af_jadzia", "af_jessica", "af_kore", "af_nicole", "af_nova",
        "af_river", "af_sarah", "af_sky", "af_v0", "af_v0bella", "af_v0irulan",
        "af_v0nicole", "af_v0sarah", "af_v0sky", "am_adam", "am_echo", "am_eric",
        "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_price_inno", "am_puck",
        "am_santa", "am_v0adam", "am_v0gurney", "am_v0michael",
    ),
    "b": ("bf_alice", "bf_emma", "bf_isabella", "bf_lily", "bf_v0emma", "bf_v0isabella", "bm_atten_inno", "bm_daniel", "bm_fable", "bm_george", "bm_lewis", "bm_v0george", "bm_v0lewis"),
    "e": ("ef_dora", "em_alex", "em_santa"),
    "f": ("ff_siwis",),
    "h": ("hf_alpha", "hf_beta", "hm_omega", "hm_psi"),
    "i": ("if_sara", "im_nicola"),
    "j": ("jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo"),
    "p": ("pf_dora", "pm_alex", "pm_santa"),
    "z": ("zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi", "zm_yunjian", "zm_yunxi", "zm_yunxia", "zm_yunyang"),
}
VOICE_LANGUAGE_CODES = {
    voice: language_code
    for language_code, voice_ids in KOKORO_VOICES.items()
    for voice in voice_ids
}
LANGUAGE_CODE_TO_PROFILE = {
    profile["lang_code"]: language
    for language, profile in LANGUAGE_PROFILES.items()
}

ALIASES = {
    "en": "en-us", "eng": "en-us", "english": "en-us", "american english": "en-us", "english us": "en-us",
    "us english": "en-us", "british english": "en-gb", "english uk": "en-gb",
    "uk english": "en-gb", "spanish": "es", "espanol": "es", "español": "es",
    "french": "fr", "francais": "fr", "français": "fr",
    "hindi": "hi", "हिंदी": "hi", "italian": "it", "italiano": "it",
    "japanese": "ja", "日本語": "ja", "pt": "pt-br", "portuguese": "pt-br",
    "brazilian portuguese": "pt-br", "português": "pt-br",
    "chinese": "zh", "mandarin": "zh", "中文": "zh",
    "spa": "es", "fra": "fr", "fre": "fr", "hin": "hi", "ita": "it",
    "jpn": "ja", "por": "pt-br", "zho": "zh", "chi": "zh", "cmn": "zh",
}

_STORE_LOCK = threading.RLock()


def supported_language_names() -> list[str]:
    return [profile["name"] for profile in LANGUAGE_PROFILES.values()]


def voices_for_language(language: Any) -> tuple[str, ...]:
    profile = profile_for_language(language)
    return KOKORO_VOICES.get(profile["lang_code"], ()) if profile else ()


def supported_voice_names() -> list[str]:
    return [voice for voices in KOKORO_VOICES.values() for voice in voices]


def normalize_voice(value: Any, language: Any = None) -> str | None:
    if value is None:
        return None
    voice = str(value).strip().lower()
    code = VOICE_LANGUAGE_CODES.get(voice)
    if code is None:
        return None
    profile = profile_for_language(language) if language is not None else None
    if profile and profile["lang_code"] != code:
        return None
    return voice


def language_for_voice(value: Any) -> str | None:
    voice = normalize_voice(value)
    code = VOICE_LANGUAGE_CODES.get(voice) if voice else None
    return LANGUAGE_CODE_TO_PROFILE.get(code) if code else None


def parse_voice_command(text: str) -> str | None:
    """Extract a known Kokoro voice ID from an explicit voice-selection request."""
    value = (text or "").strip().lower()
    match = re.search(
        r"\b(?:use|select|choose|set|switch(?:\s+to)?)\s+(?:the\s+)?(?:kokoro\s+)?voice\s+(?:to\s+)?([a-z]{2}_[a-z0-9_]+)\b",
        value,
    )
    return normalize_voice(match.group(1)) if match else None


def normalize_language(value: Any) -> str | None:
    if value is None:
        return None
    raw = str(value).strip().lower().replace("_", "-")
    if not raw:
        return None
    if raw in LANGUAGE_PROFILES:
        return raw
    if raw in ALIASES:
        return ALIASES[raw]
    # Common ASR language tags such as en-US, zh-CN, pt-BR.
    if raw.startswith("en-"):
        return "en-gb" if raw in {"en-gb", "en-uk"} else "en-us"
    if raw.startswith("zh-"):
        return "zh"
    if raw.startswith("pt-"):
        return "pt-br"
    short = raw.split("-", 1)[0]
    return short if short in LANGUAGE_PROFILES else None


def profile_for_language(language: Any) -> dict[str, str] | None:
    key = normalize_language(language)
    return LANGUAGE_PROFILES.get(key) if key else None


def _script_language(text: str) -> str | None:
    if not text:
        return None
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    if re.search(r"[\u3040-\u30FF]", text):
        return "ja"
    if re.search(r"[\u4E00-\u9FFF]", text):
        return "zh"
    # Normalize punctuation to spaces so sentence-initial/final hints such as
    # "Bonjour," and "Gracias!" still match. Keep apostrophes for phrases like
    # "s'il vous plaît" and Unicode letters/accents for multilingual text.
    normalized = re.sub(r"[^\w\s']", " ", text.lower())
    normalized = re.sub(r"\s+", " ", normalized).strip()
    lower = " " + normalized + " "
    # Short lexical hints are only a fallback when ASR supplied no language tag.
    hints = {
        "es": (" hola ", " gracias ", " por favor ", " buenos días ", " qué ", " estoy "),
        "fr": (" bonjour ", " merci ", " s'il vous plaît ", " je suis ", " vous ", " avec "),
        "it": (" ciao ", " grazie ", " per favore ", " sono ", " buongiorno ", " perché "),
        "pt-br": (" olá ", " obrigado ", " obrigada ", " por favor ", " você ", " não "),
    }
    for code, words in hints.items():
        if any(word in lower for word in words):
            return code
    if re.search(r"[ñ¿¡]", text.lower()):
        return "es"
    if re.search(r"[àâçéèêëîïôûùüÿœ]", text.lower()):
        return "fr"
    if re.search(r"[ãõ]", text.lower()):
        return "pt-br"
    if re.search(r"[ìòù]", text.lower()):
        return "it"
    return None


def detect_language(text: str, asr_language: Any = None, fallback: str = "en-us") -> str:
    """Prefer ASR language metadata, then script/lexical hints, then safe fallback."""
    detected = normalize_language(asr_language)
    if detected:
        return detected
    return _script_language(text) or normalize_language(fallback) or "en-us"


def parse_language_command(text: str) -> tuple[str, str | None] | None:
    """Return ('auto', None) or ('manual', language-code) for explicit switch requests."""
    value = (text or "").strip().lower()
    if not value:
        return None
    auto_patterns = (
        r"^\s*(?:auto(?:matic)?(?:\s+language)?(?:\s+mode)?|detect language|follow my language)(?:\s+please)?\s*[.!?।]*$",
        r"\b(?:switch|change|set|return)\s+(?:back\s+)?to\s+(?:automatic|auto)(?:\s+language)?(?:\s+mode)?\b",
        r"\b(language|भाषा)\s+(?:auto|automatic|अपने आप)\b",
    )
    if any(re.search(pattern, value) for pattern in auto_patterns):
        return ("auto", None)

    manual_patterns = (
        r"^\s*(?:please\s+)?(?:(?:can|could|would)\s+you\s+)?(?:speak|reply|respond|answer|talk)\s+(?:me\s+)?(?:in|using\s+)?(.+?)\s*[.!?।]*$",
        r"\b(?:speak|reply|respond|answer|talk|switch|change|set)(?:\s+the)?(?:\s+response)?\s+language\s+(?:to|in)\s+(.+)$",
        r"\b(?:speak|reply|respond|answer|talk)\s+(?:in|using)\s+(.+)$",
        r"\b(?:switch|change)\s+to\s+(.+)$",
        r"\b(.+?)\s+mein\s+baat\s+karo\b",
        r"\b(.+?)\s+में\s+(?:बात\s+करो|बोलो)\b",
    )
    for pattern in manual_patterns:
        match = re.search(pattern, value)
        if match:
            requested = match.group(1).strip(" .!?।")
            requested = re.sub(r"\s+(?:please|now|from now on)$", "", requested)
            code = normalize_language(requested)
            if code:
                return ("manual", code)
    return None


def _preference_path() -> Path:
    configured = os.environ.get("XIAOZHI_LANGUAGE_PREFS_FILE")
    return Path(configured) if configured else Path("data/device_language_preferences.json")


def load_device_preference(device_id: str | None) -> dict[str, str]:
    if not device_id:
        return {"mode": "auto", "language": "", "voice": ""}
    with _STORE_LOCK:
        try:
            data = json.loads(_preference_path().read_text(encoding="utf-8"))
            value = data.get(str(device_id), {})
            mode = "manual" if value.get("mode") == "manual" else "auto"
            language = normalize_language(value.get("language")) or ""
            result = {"mode": mode, "language": language if mode == "manual" else ""}
            voice = normalize_voice(value.get("voice")) or ""
            if voice:
                result["voice"] = voice
            return result
        except (FileNotFoundError, json.JSONDecodeError, OSError, AttributeError):
            return {"mode": "auto", "language": ""}


def save_device_preference(
    device_id: str | None,
    mode: str,
    language: str | None = None,
    voice: str | None = None,
) -> None:
    if not device_id:
        return
    if mode not in {"auto", "manual"}:
        raise ValueError("language mode must be 'auto' or 'manual'")
    normalized = normalize_language(language) if mode == "manual" else None
    if mode == "manual" and normalized is None:
        raise ValueError("manual language is not supported")
    path = _preference_path()
    with _STORE_LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        except json.JSONDecodeError:
            # Do not silently overwrite a corrupt preference store.
            raise ValueError(f"Invalid language preference store: {path}")
        previous = data.get(str(device_id), {})
        selected_voice = normalize_voice(voice) if voice is not None else normalize_voice(previous.get("voice"))
        data[str(device_id)] = {
            "mode": mode,
            "language": normalized or "",
            "voice": selected_voice or "",
        }
        fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
