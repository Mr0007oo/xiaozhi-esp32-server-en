import time
import os
import json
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
        self.config_response_format = config.get("response_format")
        self.output_dir = config.get("output_dir")
        self.delete_audio_file = delete_audio_file

        os.makedirs(self.output_dir, exist_ok=True)

    def requires_file(self) -> bool:
        return True

    async def speech_to_text(self, opus_data: List[bytes], session_id: str, artifacts=None) -> Tuple[Optional[str], Optional[str]]:
        file_path = None
        try:
            if artifacts is None:
                return "", None
            file_path = artifacts.file_path
                
            logger.bind(tag=TAG).info(f"file path: {file_path}")
            headers = {
                "Authorization": f"Bearer {self.api_key}",
            }
            
            # Pass the model name using the data parameter.
            data = {"model": self.model}
            response_format = self.config_response_format if hasattr(self, "config_response_format") else None
            if response_format is None and "whisper" in str(self.model or "").lower():
                # Whisper-compatible endpoints (including Groq) expose the detected
                # language in verbose_json. Keep non-Whisper models on their old API.
                response_format = "verbose_json"
            if response_format:
                data["response_format"] = response_format


            with open(file_path, "rb") as audio_file:  #Use a with statement to ensure the file is closed.
                files = {
                    "file": audio_file
                }

                start_time = time.time()
                response = requests.post(
                    self.api_url,
                    files=files,
                    data=data,
                    headers=headers
                )
                logger.bind(tag=TAG).debug(
                    f"Speech recognition duration: {time.time() - start_time:.3f}s | Result: {response.text}"
                )

            if response.status_code == 200:
                payload = response.json()
                text = payload.get("text", "") if isinstance(payload, dict) else ""
                language = payload.get("language") if isinstance(payload, dict) else None
                if language:
                    return json.dumps(
                        {"content": text, "language": language}, ensure_ascii=False
                    ), file_path
                return text, file_path
            else:
                raise Exception(f"API request failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.bind(tag=TAG).error(f"Speech recognition failed: {e}")
            return "", None
        
