import time
import os
from config.logger import setup_logging
from typing import Optional, Tuple, List
from core.providers.asr.dto.dto import InterfaceType
from core.providers.asr.base import ASRProviderBase

import requests

TAG = __name__
logger = setup_logging()


class ASRProvider(ASRProviderBase):
    def __init__(self, config: dict, delete_audio_file: bool):
        self.interface_type = InterfaceType.NON_STREAM
        self.api_key = config.get("api_key")
        self.api_url = config.get("base_url")
        self.model = config.get("model_name")
        # verbose_json includes the detected language. Endpoints that do not
        # support it are retried once without the optional response_format.
        self.response_format = config.get("response_format") or "verbose_json"
        self.output_dir = config.get("output_dir")
        self.delete_audio_file = delete_audio_file

        os.makedirs(self.output_dir, exist_ok=True)

    def requires_file(self) -> bool:
        return True

    async def speech_to_text(
        self, opus_data: List[bytes], session_id: str, artifacts=None
    ) -> Tuple[Optional[str], Optional[str]]:
        file_path = None
        try:
            if artifacts is None:
                return "", None
            file_path = artifacts.file_path

            logger.bind(tag=TAG).info(f"file path: {file_path}")
            headers = {"Authorization": f"Bearer {self.api_key}"}
            data = {"model": self.model, "response_format": self.response_format}
            # ISO-639-1 language hint is scoped to this device's current turn.
            requested_language = getattr(artifacts, "language", None)
            if requested_language:
                data["language"] = str(requested_language).split("-", 1)[0]

            with open(file_path, "rb") as audio_file:
                files = {"file": audio_file}
                start_time = time.time()
                response = requests.post(
                    self.api_url,
                    files=files,
                    data=data,
                    headers=headers,
                )

                # Some OpenAI-compatible endpoints reject verbose_json. Retry
                # with their previous default format while preserving the audio.
                if (
                    response.status_code == 400
                    and self.response_format == "verbose_json"
                    and any(
                        token in response.text.lower()
                        for token in ("response_format", "verbose_json")
                    )
                ):
                    data.pop("response_format", None)
                    audio_file.seek(0)
                    response = requests.post(
                        self.api_url,
                        files=files,
                        data=data,
                        headers=headers,
                    )

                logger.bind(tag=TAG).debug(
                    f"Speech recognition duration: {time.time() - start_time:.3f}s | Result: {response.text}"
                )

            if response.status_code == 200:
                payload = response.json()
                if isinstance(payload, dict):
                    text = payload.get("text", "")
                    language = payload.get("language")
                    if language:
                        # ASRProviderBase already serializes dict results and
                        # preserves the language field alongside speaker data.
                        return {"content": text, "language": language}, file_path
                    return text, file_path
                return str(payload or ""), file_path

            raise Exception(
                f"API request failed: {response.status_code} - {response.text}"
            )

        except Exception as e:
            logger.bind(tag=TAG).error(f"Speech recognition failed: {e}")
            return "", None
