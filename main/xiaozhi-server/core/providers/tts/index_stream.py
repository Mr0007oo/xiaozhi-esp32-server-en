import os
import time
import queue
import audioop
import aiohttp
import asyncio
import requests
import traceback
from config.logger import setup_logging
from core.utils.tts import MarkdownCleaner
from core.providers.tts.base import TTSProviderBase
from core.utils import textUtils
from core.providers.tts.dto.dto import SentenceType, ContentType, InterfaceType

TAG = __name__
logger = setup_logging()


class TTSProvider(TTSProviderBase):
    def __init__(self, config, delete_audio_file):
        super().__init__(config, delete_audio_file)
        self.interface_type = InterfaceType.SINGLE_STREAM
        self.voice = config.get("voice", "xiao_he")
        if config.get("private_voice"):
            self.voice = config.get("private_voice")
        else:
            self.voice = config.get("voice", "xiao_he")
        self.api_url = config.get("api_url", "http://8.138.114.124:11996/tts")
        self.audio_format = "pcm"
        self.before_stop_play_files = []

        # PCMBuffer zone
        self.pcm_buffer = bytearray()
        # Repeat sampling residues and ratecv Status
        self._resample_state = (b"", None)

    def _resample_to_conn(self, pcm: bytes, state):
        """Repeat interface 24k, Sampling to conn.sample_rate; Back (Data, New State)"""
        rate = getattr(self.conn, "sample_rate", 24000)
        if rate == 24000:
            return pcm, state
        pending, rstate = state
        data = pending + pcm
        data, pending = data[: len(data) // 2 * 2], data[len(data) // 2 * 2 :]
        data, rstate = audioop.ratecv(data, 2, 1, 24000, rate, rstate)
        return data, (pending, rstate)

    def tts_text_priority_thread(self):
        """Streaming text processing threads"""
        while not self.conn.stop_event.is_set():
            try:
                message = self.tts_text_queue.get(timeout=1)

                if self.conn.client_abort:
                    logger.bind(tag=TAG).info("Interrupted message received. Over.TTSText Processing Liner")
                    continue

                # Filter old wheel secondary residue text and record source rotation for backtick tags
                if message.sentence_id != self.conn.sentence_id:
                    continue
                self.current_sentence_id = message.sentence_id

                if message.sentence_type == SentenceType.FIRST:
                    # Initialize parameters, clean encoder frame and cross-section prefix
                    self.reset_stream_state()
                    self.processed_chars = 0
                    self.tts_text_buff = []
                    self.before_stop_play_files.clear()
                elif ContentType.TEXT == message.content_type:
                    self.tts_text_buff.append(message.content_detail)
                    while True:
                        segment_text = self._get_segment_text()
                        if not segment_text:
                            break
                        self.to_tts_single_stream(segment_text)

                elif ContentType.FILE == message.content_type:
                    logger.bind(tag=TAG).info(
                        f"Add audio file to playlist: {message.content_file}"
                    )
                    if message.content_file and os.path.exists(message.content_file):
                        # File audio data first
                        self._process_audio_file_stream(message.content_file, callback=lambda audio_data: self.handle_audio_file(audio_data, message.content_detail))

                if message.sentence_type == SentenceType.LAST:
                    # Processing the remaining text
                    self._process_remaining_text_stream(True)

            except queue.Empty:
                continue
            except Exception as e:
                logger.bind(tag=TAG).error(
                    f"Failed to process TTS text: {str(e)}, type: {type(e).__name__}, traceback: {traceback.format_exc()}"
                )

    def _process_remaining_text_stream(self, is_last=False):
        """Handle remaining text and generate voice
        Returns:
            bool: Successfully processed text
        """
        turn_id = getattr(self, "current_sentence_id", None)
        full_text = "".join(self.tts_text_buff)
        remaining_text = full_text[self.processed_chars :]
        if remaining_text:
            segment_text = textUtils.get_string_no_punctuation_or_emoji(remaining_text)
            if segment_text:
                self.to_tts_single_stream(segment_text, is_last)
                self.processed_chars += len(full_text)
            else:
                self._process_before_stop_play_files(turn_id)
        else:
            self._process_before_stop_play_files(turn_id)

    def to_tts_single_stream(self, text, is_last=False):
        try:
            max_repeat_time = 5
            original_text = text
            text = MarkdownCleaner.clean_markdown(text)
            if self._correct_words_pattern:
                text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], text)
            try:
                asyncio.run(self.text_to_speak(text, is_last))
            except Exception as e:
                logger.bind(tag=TAG).warning(
                    f"Voice generation failed{5 - max_repeat_time + 1}Times: {original_text}, Error: {e}"
                )
                max_repeat_time -= 1

            if max_repeat_time > 0:
                logger.bind(tag=TAG).info(
                    f"Voice generation success: {original_text}, Try again{5 - max_repeat_time}Times"
                )
            else:
                logger.bind(tag=TAG).error(
                    f"Voice generation failed: {original_text}, Check the network or service."
                )
        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to generate TTS file: {e}")
        finally:
            return None

    async def text_to_speak(self, text, is_last):
        """Fluid processingTTSAudio, only once for each sentence"""
        self.ensure_encoder()
        payload = {"text": text, "character": self.voice}

        turn_id = getattr(self, "current_sentence_id", None)
        handler = self.opus_handler_for_sentence(turn_id)

        frame_bytes = int(
            self.opus_encoder.sample_rate
            * self.opus_encoder.channels  #1
            * self.opus_encoder.frame_size_ms
            / 1000
            * 2
        )  #16-bit = 2 bytes
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.api_url, json=payload, timeout=self.tts_timeout
                ) as resp:

                    if resp.status != 200:
                        logger.bind(tag=TAG).error(
                            f"TTSRequest failed: {resp.status}, {await resp.text()}"
                        )
                        self.tts_audio_queue.put((SentenceType.LAST, [], None, turn_id))
                        return

                    self.pcm_buffer.clear()
                    self._resample_state = (b"", None)
                    self.tts_audio_queue.put((SentenceType.FIRST, [], text, turn_id))

                    # Process audio stream data
                    async for chunk in resp.content.iter_any():
                        # Interrupt./Another round, exit. Release. HTTP Stream
                        if not self.is_turn_active(turn_id):
                            return
                        data = chunk[0] if isinstance(chunk, (list, tuple)) else chunk
                        if not data:
                            continue

                        data, self._resample_state = self._resample_to_conn(
                            data, self._resample_state
                        )
                        self.pcm_buffer.extend(data)

                        while len(self.pcm_buffer) >= frame_bytes:
                            frame = bytes(self.pcm_buffer[:frame_bytes])
                            del self.pcm_buffer[:frame_bytes]

                            self.opus_encoder.encode_pcm_to_opus_stream(
                                frame,
                                end_of_stream=False,
                                callback=handler
                            )

                    # flush Data left less than a frame
                    if self.pcm_buffer:
                        self.opus_encoder.encode_pcm_to_opus_stream(
                            bytes(self.pcm_buffer),
                            end_of_stream=True,
                            callback=handler
                        )
                        self.pcm_buffer.clear()

                    # If it's the last one, the output is over.
                    if is_last:
                        self._process_before_stop_play_files(turn_id)

        except Exception as e:
            logger.bind(tag=TAG).error(f"TTSRequest abnormal.: {e}")
            self.tts_audio_queue.put((SentenceType.LAST, [], None, turn_id))

    async def close(self):
        """Resource cleansing"""
        await super().close()
        if hasattr(self, "opus_encoder"):
            self.opus_encoder.close()

    def to_tts(self, text: str) -> list:
        """Non-flowTTSProcessing, scene for testing and preserving audio files
        Args:
            text: Text to convert
        Returns:
            list: Audio data in frame format (opus Frame or PCM nudity frame)
        """
        start_time = time.time()
        text = MarkdownCleaner.clean_markdown(text)
        if self._correct_words_pattern:
            text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], text)

        payload = {"text": text, "character": self.voice}

        try:
            with requests.post(
                self.api_url, json=payload, timeout=self.tts_timeout
            ) as response:
                if response.status_code != 200:
                    logger.bind(tag=TAG).error(
                        f"TTSRequest failed: {response.status_code}, {response.text}"
                    )
                    return []

                logger.info(f"TTSRequest successful.: {text}, Time-consuming: {time.time() - start_time}sec")

                # Independent encoder and resampling state
                encoder = self._new_encoder()
                opus_datas = []
                pcm_data, _ = self._resample_to_conn(response.content, (b"", None))

                # Calculate bytes per frame
                frame_bytes = int(
                    encoder.sample_rate
                    * encoder.channels
                    * encoder.frame_size_ms
                    / 1000
                    * 2
                )

                # Frame ProcessingPCMData
                for i in range(0, len(pcm_data), frame_bytes):
                    frame = pcm_data[i : i + frame_bytes]
                    if len(frame) < frame_bytes:
                        # The last frame may not be enough. Use it.0Fill
                        frame = frame + b"\x00" * (frame_bytes - len(frame))

                    encoder.encode_pcm_to_opus_stream(
                        frame,
                        end_of_stream=(i + frame_bytes >= len(pcm_data)),
                        callback=lambda opus: opus_datas.append(opus)
                    )

                return opus_datas

        except Exception as e:
            logger.bind(tag=TAG).error(f"TTSRequest abnormal.: {e}")
            return []
