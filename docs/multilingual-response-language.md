# Multilingual response language

The WebSocket server supports per-device automatic and manual response-language
selection when the selected TTS provider is CustomTTS configured for the Kokoro
`/v1/audio/speech` endpoint.

## Supported Kokoro profiles

| Language | Kokoro code | Default voice |
|---|---:|---|
| American English | `a` | `af_heart` |
| British English | `b` | `bf_emma` |
| Spanish | `e` | `ef_dora` |
| French | `f` | `ff_siwis` |
| Hindi | `h` | `hf_alpha` |
| Italian | `i` | `if_sara` |
| Japanese | `j` | `jf_alpha` |
| Brazilian Portuguese | `p` | `pf_dora` |
| Chinese (Mandarin) | `z` | `zf_xiaobei` |

These are the nine language-code/voice combinations verified against the
deployed Kokoro API. Additional voices can be added in
`main/xiaozhi-server/core/utils/language_support.py` after they are verified.

## Switching modes by voice

Examples of manual requests:

- "Please speak in Hindi"
- "Can you speak Hindi?"
- "Switch to French"
- "Answer in Spanish"
- "Hindi mein baat karo"

Return to automatic mode with:

- "Switch to automatic"
- "Detect language"
- "Follow my language"

Manual mode overrides automatic detection until that device switches back to
automatic mode. The preference is applied before the next assistant response,
so the acknowledgement uses the newly selected language.

## Automatic detection and fallback

The server prefers language metadata from the ASR result. OpenAI-compatible
Whisper endpoints request `verbose_json` by default so the detected language
can be retained; if an endpoint explicitly rejects that format, the provider
retries once using its previous response format. FunASR language metadata is
also retained.

When ASR supplies no language metadata, the fallback detector recognizes
Devanagari, Japanese kana, Chinese Han characters, and several common Latin
language hints. This fallback is heuristic. For reliable automatic switching
among Latin-script languages, use an ASR provider that returns language
metadata. If detection is uncertain, the configured TTS language is used.

## Per-device persistence

Preferences are stored in:

`data/device_language_preferences.json`

The root Docker Compose file mounts the host's `./data` directory into the
server container, so settings survive container recreation and server restarts.
Each `device-id` receives an independent record. No SQL schema migration is
required. To move the preference store, set
`XIAOZHI_LANGUAGE_PREFS_FILE` to an absolute writable path on a persistent
volume.

Updates are atomic, and an in-process lock protects concurrent connections
handled by one server process. If the service is later scaled to multiple
server replicas, move this store to a shared database or Redis-backed
persistence layer before enabling cross-replica device sessions.

## TTS behavior

Language and voice are attached to each TTS sentence turn rather than stored as
mutable global provider settings. Only CustomTTS requests whose URL contains
`/v1/audio/speech` receive dynamic Kokoro `lang_code` and `voice`
overrides. Other TTS providers and other CustomTTS endpoints retain their
existing request behavior.
