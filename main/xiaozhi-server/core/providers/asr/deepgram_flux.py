"""Deepgram Flux multilingual streaming speech recognition."""
from __future__ import annotations

import asyncio
import json
import os
from collections import deque
from urllib.parse import urlencode

import websockets

from config.logger import setup_logging
from core.providers.asr.base import ASRProviderBase
from core.providers.asr.dto.dto import InterfaceType
from core.utils.language_support import normalize_language

TAG = __name__
logger = setup_logging()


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


class ASRProvider(ASRProviderBase):
    """Keep one Flux socket per device connection and reconfigure language hints live."""

    def __init__(self, config: dict, delete_audio_file: bool):
        super().__init__()
        self.interface_type = InterfaceType.STREAM
        self.api_key = _read_api_key(config)
        self.url = config.get("url", "wss://api.deepgram.com/v2/listen")
        self.model = config.get("model", "flux-general-multi-v1.5")
        self.encoding = config.get("encoding", "linear16")
        self.sample_rate = int(config.get("sample_rate", 16000))
        self.output_dir = config.get("output_dir", "tmp/")
        self.delete_audio_file = delete_audio_file
        self.pre_roll_frames = max(1, int(config.get("pre_roll_frames", 10)))
        self._pre_roll_audio = deque(maxlen=self.pre_roll_frames)
        hints = config.get("auto_language_hints", [])
        if isinstance(hints, str):
            hints = [item.strip() for item in hints.split(",") if item.strip()]
        self.auto_language_hints = [str(item).lower() for item in hints]
        os.makedirs(self.output_dir, exist_ok=True)

        self.asr_ws = None
        self.forward_task = None
        self.conn = None
        self.text = ""
        self.detected_language = None
        self._active_language_hints = None
        self._pending_language_hints = None
        self._last_end_turn_key = None
        self._turn_audio = []
        self._closing = False

    async def open_audio_channels(self, conn):
        self.conn = conn
        await super().open_audio_channels(conn)

    def _desired_language_hints(self, conn) -> list[str]:
        preference = getattr(conn, "language_preference", {}) or {}
        if preference.get("mode") == "manual" and preference.get("language"):
            language = normalize_language(preference["language"])
            if language:
                return [language.split("-", 1)[0]]
        return list(self.auto_language_hints)

    def _build_url(self) -> str:
        params = [
            ("model", self.model),
            ("encoding", self.encoding),
            ("sample_rate", str(self.sample_rate)),
        ]
        return self.url + "?" + urlencode(params)

    async def _connect(self, conn):
        hints = self._desired_language_hints(conn)
        self.asr_ws = await websockets.connect(
            self._build_url(),
            additional_headers={"Authorization": f"Token {self.api_key}"},
            ping_interval=20,
            ping_timeout=20,
            close_timeout=5,
            max_size=None,
        )
        # Language prompting is applied through the documented live Configure
        # message, not as an unverified URL query parameter.
        self._active_language_hints = []
        self._pending_language_hints = None
        self._last_end_turn_key = None
        self._turn_audio = []
        self.forward_task = asyncio.create_task(self._forward_results(conn))
        logger.bind(tag=TAG).info(
            f"Connected to Deepgram Flux STT model={self.model}; language hints={hints or 'auto'}"
        )

    async def _apply_language_hints(self, conn):
        desired = self._desired_language_hints(conn)
        if (
            desired == self._active_language_hints
            or self._pending_language_hints is not None
            or not self.asr_ws
        ):
            return
        await self.asr_ws.send(
            json.dumps({"type": "Configure", "language_hints": desired})
        )
        self._pending_language_hints = desired
        logger.bind(tag=TAG).info(
            f"Sent Deepgram Flux STT language update {desired or 'auto'}"
        )

    async def receive_audio(self, conn, pcm_frame, audio_have_voice):
        await super().receive_audio(conn, pcm_frame, audio_have_voice)

        if self.asr_ws is None:
            if not audio_have_voice and not conn.client_have_voice:
                self._pre_roll_audio.append(pcm_frame)
                return
            try:
                await self._connect(conn)
                await self._apply_language_hints(conn)
                # Replay only recent idle audio, not conn.asr_audio which may
                # retain a previous manual-listen turn.
                self._turn_audio = list(self._pre_roll_audio)
                self._turn_audio.append(pcm_frame)
                self._pre_roll_audio.clear()
                for cached_frame in self._turn_audio:
                    await self.asr_ws.send(cached_frame)
                return
            except Exception as exc:
                logger.bind(tag=TAG).error(
                    f"Could not connect to Deepgram Flux STT: {type(exc).__name__}: {exc}"
                )
                await self._drop_socket()
                return

        try:
            await self._apply_language_hints(conn)
            # Keep a per-turn copy. The base VAD path trims conn.asr_audio during
            # silence, but Flux may emit EndOfTurn only after that silence.
            if self._turn_audio:
                self._turn_audio.append(pcm_frame)
            elif audio_have_voice or conn.client_have_voice:
                self._turn_audio = list(self._pre_roll_audio)
                self._turn_audio.append(pcm_frame)
                self._pre_roll_audio.clear()
            else:
                self._pre_roll_audio.append(pcm_frame)
            await self.asr_ws.send(pcm_frame)
        except Exception as exc:
            logger.bind(tag=TAG).warning(
                f"Deepgram Flux STT audio send failed: {type(exc).__name__}: {exc}"
            )
            await self._drop_socket()

    async def _forward_results(self, conn):
        try:
            async for message in self.asr_ws:
                if not isinstance(message, str):
                    continue
                try:
                    payload = json.loads(message)
                except json.JSONDecodeError:
                    logger.bind(tag=TAG).warning("Ignoring malformed Deepgram Flux STT message.")
                    continue

                msg_type = payload.get("type")
                if msg_type == "Error":
                    logger.bind(tag=TAG).error(
                        f"Deepgram Flux STT error code={payload.get('code', 'unknown')}"
                    )
                    continue
                if msg_type == "ConfigureSuccess":
                    if self._pending_language_hints is not None:
                        self._active_language_hints = self._pending_language_hints
                        self._pending_language_hints = None
                        logger.bind(tag=TAG).info(
                            f"Deepgram Flux STT confirmed language hints {self._active_language_hints or 'auto'}"
                        )
                    continue
                if msg_type == "ConfigureFailure":
                    self._pending_language_hints = None
                    logger.bind(tag=TAG).warning(
                        f"Deepgram Flux STT rejected language configuration: {payload.get('message', '')}"
                    )
                    continue
                if msg_type != "TurnInfo":
                    continue

                event = payload.get("event")
                transcript = (payload.get("transcript") or "").strip()
                words = payload.get("words") or []
                if not transcript and words:
                    transcript = " ".join(
                        str(word.get("text", "")).strip()
                        for word in words
                        if word.get("text")
                    ).strip()
                if transcript:
                    self.text = transcript

                languages = payload.get("languages") or []
                detected = payload.get("language")
                if not detected and languages:
                    detected = languages[0]
                if not detected and words:
                    detected = next(
                        (word.get("language") for word in words if word.get("language")),
                        None,
                    )
                if detected:
                    self.detected_language = detected

                turn_text = transcript or self.text
                if event != "EndOfTurn" or not turn_text:
                    continue

                turn_index = payload.get("turn_index")
                turn_key = (turn_index, turn_text)
                if turn_key == self._last_end_turn_key:
                    continue
                self._last_end_turn_key = turn_key
                self.text = turn_text
                audio_snapshot = list(self._turn_audio)
                self._turn_audio = []
                self._pre_roll_audio.clear()
                if not audio_snapshot:
                    continue

                logger.bind(tag=TAG).info(
                    f"Deepgram Flux STT end-of-turn; language={self.detected_language or 'unknown'}"
                )
                try:
                    await self.handle_voice_stop(conn, audio_snapshot)
                finally:
                    self.text = ""
                    self.detected_language = None

        except asyncio.CancelledError:
            raise
        except websockets.ConnectionClosed:
            logger.bind(tag=TAG).info("Deepgram Flux STT WebSocket closed.")
        except Exception as exc:
            logger.bind(tag=TAG).error(
                f"Deepgram Flux STT receive loop failed: {type(exc).__name__}: {exc}"
            )
        finally:
            if not self._closing:
                self.asr_ws = None
                self._active_language_hints = None

    async def speech_to_text(self, opus_data, session_id, artifacts=None):
        if not self.text:
            return "", None
        result = {"content": self.text, "language": self.detected_language}
        return result, None

    def stop_ws_connection(self):
        # Flux remains open across turns; CloseStream is sent only when the
        # device connection itself is being torn down.
        return

    async def _drop_socket(self):
        ws, self.asr_ws = self.asr_ws, None
        task, self.forward_task = self.forward_task, None
        self._active_language_hints = None
        self._pending_language_hints = None
        self._turn_audio = []
        self._pre_roll_audio.clear()
        if task and task is not asyncio.current_task():
            task.cancel()
        if ws:
            try:
                await ws.close()
            except Exception:
                pass

    async def close(self):
        self._closing = True
        await self._drop_socket()
        self.text = ""
        self.detected_language = None
