import asyncio
import time
import aiohttp
import requests
from urllib.parse import urlparse, parse_qs
from typing import Optional, Dict, NamedTuple
from config.logger import setup_logging
from core.utils.cache.manager import cache_manager
from core.utils.cache.config import CacheType

TAG = __name__
logger = setup_logging()

# The name of the display to be used when a voice print was missed. I'll only give that name down there. LLM, Don't take it for real.
UNKNOWN_SPEAKER_NAME = "Unknown Talker"


class SpeakerIdentification(NamedTuple):
    """A voiceprint recognition.speaker_id It's only worth it when you have a speaker configured."""

    speaker_id: Optional[str]
    name: str


def resolve_speaker_identification(
    speaker_id: Optional[str],
    score: float,
    speaker_map: Dict[str, Dict[str, str]],
    similarity_threshold: float,
) -> SpeakerIdentification:
    """Returning the voice interface. speaker_id / score Parsing into a display name and keeping it alive. id."""
    if score < similarity_threshold:
        return SpeakerIdentification(None, UNKNOWN_SPEAKER_NAME)
    if speaker_id and speaker_id in speaker_map:
        return SpeakerIdentification(speaker_id, speaker_map[speaker_id]["name"])
    return SpeakerIdentification(None, UNKNOWN_SPEAKER_NAME)


class VoiceprintProvider:
    """Voiceprint recognition service provider"""
    
    def __init__(self, config: dict):
        self.original_url = config.get("url", "")
        self.speakers = config.get("speakers", [])
        self.speaker_map = self._parse_speakers()
        # Voiceprint recognition similarity threshold, default0.4
        self.similarity_threshold = float(config.get("similarity_threshold", 0.4))
        
        # ParsingAPIAddress and Key
        self.api_url = None
        self.api_key = None
        self.speaker_ids = []
        
        if not self.original_url:
            logger.bind(tag=TAG).warning("Soundprint recognitionURLUnconfigured, soundprint recognition will be disabled")
            self.enabled = False
        else:
            # ParsingURLandkey
            parsed_url = urlparse(self.original_url)
            base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
            
            # Extract from query parameterskey
            query_params = parse_qs(parsed_url.query)
            self.api_key = query_params.get('key', [''])[0]
            
            if not self.api_key:
                logger.bind(tag=TAG).error("URLNot FoundkeyParameters, soundprint recognition will be disabled")
                self.enabled = False
            else:
                # ConstructidentifyInterface Address
                self.api_url = f"{base_url}/voiceprint/identify"
                
                # Rippingspeaker_ids
                for speaker_str in self.speakers:
                    try:
                        parts = speaker_str.split(",", 2)
                        if len(parts) >= 1:
                            speaker_id = parts[0].strip()
                            self.speaker_ids.append(speaker_id)
                    except Exception:
                        continue
                
                # Check for valid voice profiles
                if not self.speaker_ids:
                    logger.bind(tag=TAG).warning("No valid speaker configured. Soundprint recognition disabled.")
                    self.enabled = False
                else:
                    # Health check to verify server availability
                    if self._check_server_health():
                        self.enabled = True
                        logger.bind(tag=TAG).info(f"Soundprint recognition enabled: API={self.api_url}, Talker.={len(self.speaker_ids)}individual, Similarity threshold={self.similarity_threshold}")
                    else:
                        self.enabled = False
                        logger.bind(tag=TAG).warning(f"Soundprint recognition server not available, Soundprint recognition disabled: {self.api_url}")
    
    def _parse_speakers(self) -> Dict[str, Dict[str, str]]:
        """Parsing Talker Configuration"""
        speaker_map = {}
        for speaker_str in self.speakers:
            try:
                parts = speaker_str.split(",", 2)
                if len(parts) >= 3:
                    speaker_id, name, description = parts[0].strip(), parts[1].strip(), parts[2].strip()
                    speaker_map[speaker_id] = {
                        "name": name,
                        "description": description
                    }
            except Exception as e:
                logger.bind(tag=TAG).warning(f"Parsing speaker configuration failed: {speaker_str}, Error: {e}")
        return speaker_map
    
    def _check_server_health(self) -> bool:
        """Check the soundprint recognition server health status"""
        if not self.api_url or not self.api_key:
            return False
    
        cache_key = f"{self.api_url}:{self.api_key}"
        
        # Check Cache
        cached_result = cache_manager.get(CacheType.VOICEPRINT_HEALTH, cache_key)
        if cached_result is not None:
            logger.bind(tag=TAG).debug(f"Use cache health: {cached_result}")
            return cached_result
        
        # Cache expired or non-existent
        logger.bind(tag=TAG).info("Perform voice-print server health check")
        
        try:
            # Health screeningURL
            parsed_url = urlparse(self.api_url)
            health_url = f"{parsed_url.scheme}://{parsed_url.netloc}/voiceprint/health?key={self.api_key}"
            
            # Send a health check-up request
            response = requests.get(health_url, timeout=3)
            
            if response.status_code == 200:
                result = response.json()
                if result.get("status") == "healthy":
                    logger.bind(tag=TAG).info("Soundprint recognition server health check passed.")
                    is_healthy = True
                else:
                    logger.bind(tag=TAG).warning(f"Soundprint recognition server is abnormal.: {result}")
                    is_healthy = False
            else:
                logger.bind(tag=TAG).warning(f"Soundprint recognition server health check failed: HTTP {response.status_code}")
                is_healthy = False
                
        except requests.exceptions.ConnectTimeout:
            logger.bind(tag=TAG).warning("Soundprint recognition server connection timed out")
            is_healthy = False
        except requests.exceptions.ConnectionError:
            logger.bind(tag=TAG).warning("Voiceprint recognition server connection denied")
            is_healthy = False
        except Exception as e:
            logger.bind(tag=TAG).warning(f"Soundprint recognition server health check abnormal.: {e}")
            is_healthy = False
        
        # Use global cache manager cache results
        cache_manager.set(CacheType.VOICEPRINT_HEALTH, cache_key, is_healthy)
        logger.bind(tag=TAG).info(f"Health check results are on hold.: {is_healthy}")
        
        return is_healthy
    
    async def identify_speaker(self, audio_data: bytes, session_id: str) -> Optional[str]:
        """Identify the speaker, return the display name. Yes. speaker_id Time identify_speaker_detail."""
        identified = await self.identify_speaker_detail(audio_data, session_id)
        if identified is None:
            return None
        return identified.name

    async def identify_speaker_detail(
        self, audio_data: bytes, session_id: str
    ) -> Optional[SpeakerIdentification]:
        """Identify the speaker and return the voice print at the same time id And display name."""
        if not self.enabled or not self.api_url or not self.api_key:
            logger.bind(tag=TAG).debug("Soundprint recognition disabled or not configured, skip recognition")
            return None
            
        try:
            api_start_time = time.monotonic()
            
            # Prepare for request header.
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Accept': 'application/json'
            }
            
            # Ready.multipart/form-dataData
            data = aiohttp.FormData()
            data.add_field('speaker_ids', ','.join(self.speaker_ids))
            data.add_field('file', audio_data, filename='audio.wav', content_type='audio/wav')
            
            timeout = aiohttp.ClientTimeout(total=10)
            
            # Network Request
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(self.api_url, headers=headers, data=data) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        speaker_id = result.get("speaker_id")
                        score = result.get("score", 0)
                        total_elapsed_time = time.monotonic() - api_start_time
                        
                        logger.bind(tag=TAG).info(f"Soundprint recognition time-consuming: {total_elapsed_time:.3f}s")
                        
                        identified = resolve_speaker_identification(
                            speaker_id, score, self.speaker_map, self.similarity_threshold
                        )
                        # Three outcomes: hit. / Below threshold / idNot in Configuration
                        if identified.speaker_id:
                            logger.bind(tag=TAG).info(
                                f"Soundprint recognition successful.: {identified.name} (id: {identified.speaker_id}, Similarity: {score:.3f})"
                            )
                        elif score < self.similarity_threshold:
                            logger.bind(tag=TAG).warning(f"Soundprint recognition similarity{score:.3f}Below threshold{self.similarity_threshold}")
                        else:
                            logger.bind(tag=TAG).warning(f"Unknown speakerID: {speaker_id}")
                        return identified
                    else:
                        logger.bind(tag=TAG).error(f"Soundprint recognitionAPIError: HTTP {response.status}")
                        return None
                        
        except asyncio.TimeoutError:
            elapsed = time.monotonic() - api_start_time
            logger.bind(tag=TAG).error(f"Soundprint recognition timeout: {elapsed:.3f}s")
            return None
        except Exception as e:
            elapsed = time.monotonic() - api_start_time
            logger.bind(tag=TAG).error(f"Soundprint recognition failed: {e}")
            return None

