"""Deepgram Flux TTS provider using the turn-based /v2/speak WebSocket."""
from __future__ import annotations

import asyncio
import io
import json
import os
import wave
from urllib.parse import urlencode

from websockets.sync.client import connect

from config.logger import setup_logging
from core.providers.tts.base import TTSProviderBase
from core.utils.language_support import (
    DEEPGRAM_DEFAULT_VOICES,
    DEEPGRAM_LANGUAGE_GROUPS,
    normalize_language,
    normalize_voice,
)

TAG = __name__
logger = setup_logging()

ENGLISH_REGIONAL_DEFAULTS = {"en-gb": "flux-warren-en"}


def _read_api_key(config: dict) -> str:
    value = config.get("api_key")
    if value:
        return str(value).strip()
    path = config.get("api_key_file")
    if path:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                value = handle.read().strip()
            if value:
                return value
        except OSError:
            # The environment secret remains a safe fallback for container tests.
            pass
    env_name = config.get("api_key_env", "DEEPGRAM_API_KEY")
    value = os.getenv(env_name, "")
    if value:
        return value.strip()
    raise ValueError("Deepgram API key is missing; configure api_key_file or api_key_env.")


class TTSProvider(TTSProviderBase):
    TTS_PARAM_CONFIG = [
        ("ttsRate", "speed", 0.5, 1.5, 1.0, lambda value: round(float(value), 2)),
    ]

    def __init__(self, config, delete_audio_file):
        super().__init__(config, delete_audio_file)
        self.api_key = _read_api_key(config)
        self.voice_catalog = "deepgram_flux"
        self.url = config.get("url", "wss://api.deepgram.com/v2/speak")
        self.sample_rate = int(config.get("sample_rate", 16000))
        self.encoding = config.get("encoding", "linear16")
        self.speed = float(config.get("speed", 1.0))
        self.default_hindi_voice = config.get("default_hindi_voice", "flux-ajay-hi")
        self.default_english_voice = config.get("default_english_voice", "flux-sienna-en")
        self.default_model = config.get("model", self.default_english_voice)
        self.audio_file_type = "wav"
        self._ws = None
        self._ws_model = None
        self._ws_params = None
        self._apply_percentage_params(config)

    def _voice_for_turn(self) -> str:
        language = normalize_language(self.current_turn_language, provider="deepgram_flux")
        selected = normalize_voice(
            self.current_turn_voice, language, provider="deepgram_flux"
        )
        if selected:
            return selected
        if language == "hi":
            configured = normalize_voice(
                self.default_hindi_voice, "hi", provider="deepgram_flux"
            )
            return configured or DEEPGRAM_DEFAULT_VOICES["hi"]
        if language == "en-us":
            configured = normalize_voice(
                self.default_english_voice, "en-us", provider="deepgram_flux"
            )
            return configured or DEEPGRAM_DEFAULT_VOICES["en-us"]
        if language == "en-gb":
            return ENGLISH_REGIONAL_DEFAULTS["en-gb"]
        catalogue_language = DEEPGRAM_LANGUAGE_GROUPS.get(language, language)
        return DEEPGRAM_DEFAULT_VOICES.get(catalogue_language, self.default_model)

    def _connect(self, model: str):
        if self._ws is not None and self._ws_model == model:
            return
        self._close_socket()
        params = {
            "model": model,
            "encoding": self.encoding,
            "sample_rate": str(self.sample_rate),
            "speed": str(self.speed),
        }
        uri = self.url + "?" + urlencode(params)
        self._ws = connect(
            uri,
            additional_headers={"Authorization": f"Token {self.api_key}"},
            open_timeout=self.tts_timeout,
            close_timeout=5,
            max_size=4_000_000,
        )
        self._ws_model = model
        self._ws_params = params
        logger.bind(tag=TAG).info(f"Connected to Deepgram Flux TTS model={model}")

    def _close_socket(self):
        ws, self._ws = self._ws, None
        self._ws_model = None
        self._ws_params = None
        if ws is not None:
            try:
                ws.send(json.dumps({"type": "Close"}))
            except Exception:
                pass
            try:
                ws.close()
            except Exception:
                pass

    def _synthesize_pcm(self, text: str, model: str) -> bytes:
        self._connect(model)
        self._ws.send(json.dumps({"type": "Speak", "text": text}))
        self._ws.send(json.dumps({"type": "Flush"}))

        chunks = []
        completed = False
        while True:
            message = self._ws.recv(timeout=self.tts_timeout)
            if isinstance(message, bytes):
                chunks.append(message)
                continue

            try:
                payload = json.loads(message)
            except (TypeError, json.JSONDecodeError):
                continue

            msg_type = payload.get("type")
            if msg_type == "SpeechMetadata":
                completed = True
                break
            if msg_type == "Error":
                raise RuntimeError(
                    f"Deepgram Flux TTS error {payload.get('code', 'unknown')}"
                )
            if msg_type == "Warning":
                logger.bind(tag=TAG).warning(
                    f"Deepgram Flux TTS warning {payload.get('code', 'unknown')}"
                )

        pcm = b"".join(chunks)
        if not completed or not pcm:
            raise RuntimeError("Deepgram Flux TTS returned no completed audio.")
        return pcm

    def _pcm_to_wav(self, pcm: bytes) -> bytes:
        output = io.BytesIO()
        with wave.open(output, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(self.sample_rate)
            wav_file.writeframes(pcm)
        return output.getvalue()

    async def text_to_speak(self, text, output_file):
        model = self._voice_for_turn()
        try:
            # The websocket client is synchronous; keep network waits off the
            # asyncio loop so other device sessions and keepalives continue.
            pcm = await asyncio.to_thread(self._synthesize_pcm, text, model)
            audio = self._pcm_to_wav(pcm)
            if output_file:
                os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
                with open(output_file, "wb") as handle:
                    handle.write(audio)
                return None
            return audio
        except Exception:
            # A failed socket must not poison the next sentence or language.
            self._close_socket()
            raise

    async def close(self):
        await asyncio.to_thread(self._close_socket)
        await super().close()
