"""Per-turn language resolution for the multilingual Kokoro voice path.

Keep this module dependency-free so language selection can be unit-tested without
loading ASR, LLM, database, or TTS providers.
"""
from __future__ import annotations

import re
from typing import Optional


# These are the nine Kokoro language codes/voice pairs verified against the
# user's hosted Kokoro service. Add entries only after the endpoint accepts them.
KOKORO_LANGUAGES = {
    "a": {"name": "American English", "voice": "af_heart", "asr": {"en", "eng"}},
    "b": {"name": "British English", "voice": "bf_emma", "asr": set()},
    "e": {"name": "Spanish", "voice": "ef_dora", "asr": {"es", "spa"}},
    "f": {"name": "French", "voice": "ff_siwis", "asr": {"fr", "fra", "fre"}},
    "h": {"name": "Hindi", "voice": "hf_alpha", "asr": {"hi", "hin"}},
    "i": {"name": "Italian", "voice": "if_sara", "asr": {"it", "ita"}},
    "j": {"name": "Japanese", "voice": "jf_alpha", "asr": {"ja", "jpn"}},
    "p": {"name": "Brazilian Portuguese", "voice": "pf_dora", "asr": {"pt", "por"}},
    "z": {"name": "Chinese (Mandarin)", "voice": "zf_xiaobei", "asr": {"zh", "zho", "chi", "cmn"}},
}

_LANGUAGE_ALIASES = {
    "a": ("american english", "english", "english us", "us english"),
    "b": ("british english", "english uk", "uk english"),
    "e": ("spanish", "español", "espanol", "castellano"),
    "f": ("french", "français", "francais"),
    "h": ("hindi", "हिंदी", "हिन्दी"),
    "i": ("italian", "italiano"),
    "j": ("japanese", "日本語", "にほんご"),
    "p": ("brazilian portuguese", "portuguese", "português", "portugues"),
    "z": ("chinese", "mandarin", "中文", "普通话", "普通話"),
}

_AUTO_PATTERNS = (
    r"\b(?:switch|change|return)\s+to\s+(?:automatic|auto)(?:\s+language)?\b",
    r"\b(?:automatic|auto)\s+language\s+mode\b",
    r"\bdetect\s+(?:my|the)\s+language\b",
    r"\b(?:reset|clear)\s+(?:the\s+)?language\s+(?:preference|setting)\b",
    r"स्वचालित भाषा",
    r"अपने आप भाषा पहचान",
)


def supported_language_list() -> list[dict[str, str]]:
    """Return a fresh, serializable list of verified Kokoro language choices."""
    return [
        {"code": code, "name": item["name"], "voice": item["voice"]}
        for code, item in KOKORO_LANGUAGES.items()
    ]


def _normalise_tag(language_tag: Optional[str]) -> str:
    if not language_tag:
        return ""
    tag = str(language_tag).strip().lower().replace("_", "-")
    return tag.split("-", 1)[0]


def language_code_from_asr(language_tag: Optional[str]) -> Optional[str]:
    """Map ASR language metadata to a tested Kokoro code."""
    tag = _normalise_tag(language_tag)
    if not tag:
        return None
    for code, item in KOKORO_LANGUAGES.items():
        if tag in item["asr"]:
            return code
    return None


def detect_script_language(text: str) -> Optional[str]:
    """Conservative script fallback for languages with distinctive Unicode ranges."""
    if not text:
        return None
    points = [ord(char) for char in text if not char.isspace()]
    if not points:
        return None
    if any(0x3040 <= point <= 0x30FF for point in points):
        return "j"
    if any(0x0900 <= point <= 0x097F for point in points):
        return "h"
    if any(0x4E00 <= point <= 0x9FFF for point in points):
        return "z"
    return None


def resolve_automatic_language(
    language_tag: Optional[str] = None,
    text: str = "",
    default_code: str = "a",
) -> dict[str, str]:
    """Resolve ASR metadata first, then safe script hints, then configured default."""
    code = language_code_from_asr(language_tag) or detect_script_language(text)
    if code not in KOKORO_LANGUAGES:
        code = default_code if default_code in KOKORO_LANGUAGES else "a"
    item = KOKORO_LANGUAGES[code]
    return {"code": code, "name": item["name"], "voice": item["voice"]}


def parse_language_command(text: str) -> Optional[dict[str, str]]:
    """Return a manual language selection or an auto-mode reset; otherwise None."""
    if not text:
        return None
    value = " ".join(str(text).strip().lower().split())
    if any(re.search(pattern, value, re.IGNORECASE) for pattern in _AUTO_PATTERNS):
        return {"mode": "auto"}

    command_prefix = re.search(
        r"^(?:please\s+)?(?:switch|change|set|speak|reply|answer|talk)(?:\s+the)?"
        r"(?:\s+language)?(?:\s+to|\s+in|\s+using)?\s+(.+?)\s*[.!?।]*$",
        value,
        re.IGNORECASE,
    )
    hindi_command = any(phrase in value for phrase in ("हिंदी में बोलो", "हिन्दी में बोलो", "हिंदी में बात करो", "हिन्दी में बात करो"))
    chinese_command = any(phrase in value for phrase in ("用中文", "说中文", "使用中文"))
    japanese_command = any(phrase in value for phrase in ("日本語で", "日本語を話して"))

    candidate = command_prefix.group(1) if command_prefix else ""
    if hindi_command:
        candidate = "hindi"
    elif chinese_command:
        candidate = "chinese"
    elif japanese_command:
        candidate = "japanese"

    candidate = candidate.strip(" \"'")
    if not candidate:
        return None
    candidate = re.sub(r"\s+(?:please|now|from now on)$", "", candidate)
    for code, aliases in _LANGUAGE_ALIASES.items():
        if candidate in aliases or any(candidate.startswith(alias + " ") for alias in aliases):
            item = KOKORO_LANGUAGES[code]
            return {"mode": "manual", "code": code, "name": item["name"], "voice": item["voice"]}
    return None
