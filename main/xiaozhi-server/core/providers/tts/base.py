import os
import re
import math
import uuid
import queue
import asyncio
import threading
import traceback

from datetime import datetime
from core.utils import textUtils
from typing import Callable, Any, Optional
from abc import ABC, abstractmethod
from config.logger import setup_logging
from core.utils import opus_encoder_utils
from core.utils import pcm_encoder_utils
from core.utils.tts import MarkdownCleaner, convert_percentage_to_range
from core.utils.output_counter import add_device_output
from core.handle.reportHandle import enqueue_tts_report
from core.handle.sendAudioHandle import sendAudioMessage
from core.utils.util import audio_bytes_to_data_stream, audio_to_data_stream
from core.providers.tts.dto.dto import (
    TTSMessageDTO,
    SentenceType,
    ContentType,
    InterfaceType,
)

TAG = __name__
logger = setup_logging()


class TTSProviderBase(ABC):
    def __init__(self, config, delete_audio_file):
        self.interface_type = InterfaceType.NON_STREAM
        self.conn = None
        self.delete_audio_file = delete_audio_file
        self.audio_file_type = "wav"
        self.output_file = config.get("output_dir", "tmp/")
        self.tts_timeout = float(config.get("tts_timeout", 15))
        if not math.isfinite(self.tts_timeout) or self.tts_timeout <= 0:
            raise ValueError("tts_timeout must be a positive finite number")
        self.tts_text_queue = queue.Queue()
        self.tts_audio_queue = queue.Queue()
        self.tts_audio_first_sentence = True
        self.before_stop_play_files = []
        self.report_on_last = False
        # sentence_id Map to text for currentTTSGet the correct subtitle text
        self._sentence_text_map = {}
        # Language is keyed by sentence_id so overlapping/aborted turns cannot
        # change the voice selected for another turn on this connection.
        self._turn_languages = {}
        self._turn_voices = {}
        self.current_turn_language = None
        self.current_turn_voice = None
        # Load replacement words for one-time regular replacement
        raw_words = config.get("correct_words", [])
        self.correct_words = {}
        for item in raw_words:
            parts = item.split("|", 1)
            if len(parts) == 2:
                self.correct_words[parts[0]] = parts[1]
        # Build a regular expression, using the maximum matching priority ( sorted and converted)
        if self.correct_words:
            # PresskeyLength descending order, long matching first, avoiding short word interference
            sorted_keys = sorted(self.correct_words.keys(), key=len, reverse=True)
            pattern_str = "|".join(re.escape(k) for k in sorted_keys)
            self._correct_words_pattern = re.compile(pattern_str)
            # Builds a reverse replacement regular for use inTTSReplaced text returned to original (subtitle display)
            reverse_map = {v: k for k, v in self.correct_words.items()}
            sorted_reverse_keys = sorted(reverse_map.keys(), key=len, reverse=True)
            reverse_pattern_str = "|".join(re.escape(k) for k in sorted_reverse_keys)
            self._reverse_words_pattern = re.compile(reverse_pattern_str)
            self._reverse_words_map = reverse_map
            # Stream slide window: replace dictionary by first word grouping for quick search
            self._words_by_first_char = {}
            for key in sorted_keys:  #Use ordered down lengthkeys, Make sure long word matches first.
                first_char = key[0] if key else ""
                if first_char not in self._words_by_first_char:
                    self._words_by_first_char[first_char] = []
                self._words_by_first_char[first_char].append(key)
        else:
            self._correct_words_pattern = None
            self._reverse_words_pattern = None
            self._reverse_words_map = None

        # Streaming Slide Window: Cache Text to Match
        self._pending_prefix = ""
        self.tts_text_buff = []
        self.punctuations = (
            "。",
            "？",
            "?",
            "！",
            "!",
            "；",
            ";",
            "：",
        )
        self.first_sentence_punctuations = (
            "，",
            "~",
            "、",
            ",",
            "。",
            "？",
            "?",
            "！",
            "!",
            "；",
            ";",
            "：",
        )
        self.processed_chars = 0
        self.is_first_sentence = True

    def generate_filename(self, extension=".wav"):
        return os.path.join(
            self.output_file,
            f"tts-{datetime.now().date()}@{uuid.uuid4().hex}{extension}",
        )

    def is_turn_active(self, sentence_id):
        """Whether the rotation is still valid: uninterrupted and unaltered."""
        return not self.conn.client_abort and sentence_id == self.conn.sentence_id

    def opus_handler_for_sentence(self, sentence_id):
        """The source wheel is captured. Code calls are not shared ID Relabel old audio."""
        def handle(opus_data):
            if not self.is_turn_active(sentence_id):
                return
            self.tts_audio_queue.put((SentenceType.MIDDLE, opus_data, None, sentence_id))

        return handle

    def handle_audio_file(self, file_audio: bytes, text):
        self.before_stop_play_files.append((file_audio, text))

    def output_is_opus(self) -> bool:
        return getattr(self.conn, "audio_format", "opus") != "pcm"

    def _new_encoder(self):
        """New encoder in connection format (required for sharing when independent status is required) opus_encoder）"""
        rate = getattr(self.conn, "sample_rate", 24000)
        if self.output_is_opus():
            return opus_encoder_utils.OpusEncoderUtils(
                sample_rate=rate, channels=1, frame_size_ms=60
            )
        return pcm_encoder_utils.PcmFrameEncoder(
            sample_rate=rate, channels=1, frame_size_ms=60
        )

    def ensure_encoder(self):
        """By Connection Format/Sampling rate returns the encoder and is reused if it remains unchanged; sampling rate is taken conn.sample_rate"""
        rate = getattr(self.conn, "sample_rate", 24000)
        encoder = getattr(self, "opus_encoder", None)
        if (
            encoder is not None
            and isinstance(encoder, pcm_encoder_utils.PcmFrameEncoder)
            == (not self.output_is_opus())
            and encoder.sample_rate == rate
        ):
            return encoder
        self.opus_encoder = self._new_encoder()
        return self.opus_encoder

    def to_tts_stream(self, text, opus_handler: Callable[[bytes], None] = None) -> None:
        self.ensure_encoder()
        # Keep original text for display/Report
        original_text = text
        text = MarkdownCleaner.clean_markdown(text)
        # Use regular one-time replacement to avoid past and partial matching problems
        if self._correct_words_pattern:
            text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], text)
        max_repeat_time = 5
        if self.delete_audio_file:
            # Direct conversion of files to audio data that need to be deleted
            while max_repeat_time > 0:
                try:
                    audio_bytes = asyncio.run(self.text_to_speak(text, None))
                    if audio_bytes:
                        # Use original text for display/Report
                        self.tts_audio_queue.put((SentenceType.FIRST, None, original_text, getattr(self, 'current_sentence_id', None)))
                        audio_bytes_to_data_stream(
                            audio_bytes,
                            file_type=self.audio_file_type,
                            is_opus=self.output_is_opus(),
                            callback=opus_handler,
                            sample_rate=self.conn.sample_rate,
                            opus_encoder=None,
                        )
                        break
                    else:
                        max_repeat_time -= 1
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
            return None
        else:
            tmp_file = self.generate_filename()
            try:
                while not os.path.exists(tmp_file) and max_repeat_time > 0:
                    try:
                        asyncio.run(self.text_to_speak(text, tmp_file))
                    except Exception as e:
                        logger.bind(tag=TAG).warning(
                            f"Voice generation failed{5 - max_repeat_time + 1}Times: {original_text}, Error: {e}"
                        )
                        # Successfully executed, delete file
                        if os.path.exists(tmp_file):
                            os.remove(tmp_file)
                        max_repeat_time -= 1

                if max_repeat_time > 0:
                    logger.bind(tag=TAG).info(
                        f"Voice generation success: {original_text}:{tmp_file}, Try again{5 - max_repeat_time}Times"
                    )
                else:
                    logger.bind(tag=TAG).error(
                        f"Voice generation failed: {original_text}, Check the network or service."
                    )
                self.tts_audio_queue.put((SentenceType.FIRST, None, original_text, getattr(self, 'current_sentence_id', None)))
                self._process_audio_file_stream(tmp_file, callback=opus_handler)
            except Exception as e:
                logger.bind(tag=TAG).error(f"Failed to generate TTS file: {e}")
                return None
    
    def to_tts(self, text):
        self.ensure_encoder()
        # Keep original text for the log/Show
        original_text = text
        text = MarkdownCleaner.clean_markdown(text)
        if self._correct_words_pattern:
            text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], text)
        max_repeat_time = 5
        if self.delete_audio_file:
            # Direct conversion of files to audio data that need to be deleted
            while max_repeat_time > 0:
                try:
                    audio_bytes = asyncio.run(self.text_to_speak(text, None))
                    if audio_bytes:
                        audio_datas = []
                        audio_bytes_to_data_stream(
                            audio_bytes,
                            file_type=self.audio_file_type,
                            is_opus=self.output_is_opus(),
                            callback=lambda data: audio_datas.append(data),
                            sample_rate=self.conn.sample_rate,
                            opus_encoder=None,
                        )
                        return audio_datas
                    else:
                        max_repeat_time -= 1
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
            return None
        else:
            tmp_file = self.generate_filename()
            try:
                while not os.path.exists(tmp_file) and max_repeat_time > 0:
                    try:
                        asyncio.run(self.text_to_speak(text, tmp_file))
                    except Exception as e:
                        logger.bind(tag=TAG).warning(
                            f"Voice generation failed{5 - max_repeat_time + 1}Times: {original_text}, Error: {e}"
                        )
                        # Successfully executed, delete file
                        if os.path.exists(tmp_file):
                            os.remove(tmp_file)
                        max_repeat_time -= 1

                if max_repeat_time > 0:
                    logger.bind(tag=TAG).info(
                        f"Voice generation success: {original_text}:{tmp_file}, Try again{5 - max_repeat_time}Times"
                    )
                else:
                    logger.bind(tag=TAG).error(
                        f"Voice generation failed: {original_text}, Check the network or service."
                    )

                return tmp_file
            except Exception as e:
                logger.bind(tag=TAG).error(f"Failed to generate TTS file: {e}")
                return None

    @abstractmethod
    async def text_to_speak(self, text, output_file):
        pass

    def audio_to_pcm_data_stream(
        self, audio_file_path, callback: Callable[[Any], Any] = None
    ):
        """Convert audio files toPCMEncode"""
        return audio_to_data_stream(audio_file_path, is_opus=False, callback=callback, sample_rate=self.conn.sample_rate, opus_encoder=None)

    def audio_to_opus_data_stream(
        self, audio_file_path, callback: Callable[[Any], Any] = None
    ):
        """Audio File Transfer Opus; Encoders are created every time to avoid sharing with current threads"""
        return audio_to_data_stream(audio_file_path, is_opus=True, callback=callback, sample_rate=self.conn.sample_rate)

    def tts_one_sentence(
        self,
        conn,
        content_type,
        content_detail=None,
        content_file=None,
        sentence_id=None,
    ):
        """Send a message."""
        if not sentence_id:
            if conn.sentence_id:
                sentence_id = conn.sentence_id
            else:
                sentence_id = str(uuid.uuid4().hex)
                conn.sentence_id = sentence_id
        # For text of single sentence, in subparagraphs
        segments = re.split(r"([。！？!?；;\n])", content_detail)
        for seg in segments:
            self.tts_text_queue.put(
                TTSMessageDTO(
                    sentence_id=sentence_id,
                    sentence_type=SentenceType.MIDDLE,
                    content_type=content_type,
                    content_detail=seg,
                    content_file=content_file,
                )
            )

    async def open_audio_channels(self, conn):
        self.conn = conn
        # Double-flow direct reference, encoder first
        self.ensure_encoder()

        # tts Indigestion Thread
        self.tts_priority_thread = threading.Thread(
            target=self.tts_text_priority_thread, daemon=True
        )
        self.tts_priority_thread.start()

        # Audio Play Indigestion Thread
        self.audio_play_priority_thread = threading.Thread(
            target=self._audio_play_priority_thread, daemon=True
        )
        self.audio_play_priority_thread.start()

    def set_turn_language(self, sentence_id, language, voice=None):
        """Set language and optional voice for one sentence/turn only."""
        if not sentence_id or not language:
            return
        self._turn_languages[sentence_id] = language
        if voice:
            self._turn_voices[sentence_id] = voice
        else:
            self._turn_voices.pop(sentence_id, None)
        if len(self._turn_languages) > 20:
            oldest = next(iter(self._turn_languages))
            self._turn_languages.pop(oldest, None)
            self._turn_voices.pop(oldest, None)

    def store_tts_text(self, sentence_id, text):
        """Storage Assign sentence_id corresponding text, for flowTTSGet the correct subtitle text

        Args:
            sentence_id: SessionID
            text: Text to store
        """
        if sentence_id and text:
            self._sentence_text_map[sentence_id] = text
            # Only recent 5 One, keep the memory from leaking.
            if len(self._sentence_text_map) > 5:
                oldest = next(iter(self._sentence_text_map))
                del self._sentence_text_map[oldest]

    def get_tts_text(self, sentence_id):
        """Get Assigned sentence_id Corresponding Text

        Args:
            sentence_id: SessionID

        Returns:
            str: corresponding text, if no return exists None
        """
        return self._sentence_text_map.get(sentence_id)

    def clear_tts_text(self, sentence_id):
        """Clear Assigned sentence_id text

        Args:
            sentence_id: SessionID
        """
        if sentence_id in self._sentence_text_map:
            del self._sentence_text_map[sentence_id]

    def _restore_original_text(self, text):
        if not self._reverse_words_pattern or not text:
            return text
        return self._reverse_words_pattern.sub(
            lambda m: self._reverse_words_map[m.group(0)], text
        )

    # The default is a non-flowing approach.
    # Fluid processor: Write
    def tts_text_priority_thread(self):
        while not self.conn.stop_event.is_set():
            try:
                message = self.tts_text_queue.get(timeout=1)
                self.current_turn_language = self._turn_languages.get(message.sentence_id)
                self.current_turn_voice = self._turn_voices.get(message.sentence_id)
                if self.conn.client_abort:
                    logger.bind(tag=TAG).info("Interrupted message received. Over.TTSText Processing Liner")
                    continue
                # peer sentence_id matches
                if message.sentence_id != self.conn.sentence_id:
                    continue
                opus_handler = self.opus_handler_for_sentence(message.sentence_id)
                if message.sentence_type == SentenceType.FIRST:
                    self.current_sentence_id = message.sentence_id
                    self.processed_chars = 0
                    self.tts_text_buff = []
                    self.is_first_sentence = True
                    self.tts_audio_first_sentence = True
                    self.before_stop_play_files.clear()
                elif ContentType.TEXT == message.content_type:
                    self.tts_text_buff.append(message.content_detail)
                    while True:
                        segment_text = self._get_segment_text()
                        if not segment_text:
                            break
                        self.to_tts_stream(segment_text, opus_handler=opus_handler)
                elif ContentType.FILE == message.content_type:
                    self._process_remaining_text_stream(opus_handler=opus_handler)
                    tts_file = message.content_file
                    if tts_file and os.path.exists(tts_file):
                        self._process_audio_file_stream(
                            tts_file, callback=opus_handler
                        )
                if message.sentence_type == SentenceType.LAST:
                    self._process_remaining_text_stream(opus_handler=opus_handler)
                    self.tts_audio_queue.put(
                        (message.sentence_type, [], message.content_detail, message.sentence_id)
                    )
                    self._turn_languages.pop(message.sentence_id, None)
                    self._turn_voices.pop(message.sentence_id, None)
                    self.current_turn_language = None
                    self.current_turn_voice = None

            except queue.Empty:
                continue
            except Exception as e:
                logger.bind(tag=TAG).error(
                    f"Failed to process TTS text: {str(e)}, type: {type(e).__name__}, traceback: {traceback.format_exc()}"
                )
                continue

    def _audio_play_priority_thread(self):
        # Text and audio lists to report
        enqueue_text = None
        enqueue_audio = []
        while not self.conn.stop_event.is_set():
            text = None
            try:
                try:
                    item = self.tts_audio_queue.get(timeout=0.1)
                    if len(item) == 4:
                        sentence_type, audio_datas, text, sentence_id = item
                    else:
                        sentence_type, audio_datas, text = item
                        sentence_id = None
                except queue.Empty:
                    if self.conn.stop_event.is_set():
                        break
                    continue

                if self.conn.client_abort:
                    logger.bind(tag=TAG).debug("We've got a break signal. Skip current audio data.")
                    enqueue_text, enqueue_audio = None, []
                    continue

                if sentence_id is not None and sentence_id != self.conn.sentence_id:
                    # Synchronize the reported buffers when discarding remnants of old ships to prevent them from being reported in the next round
                    enqueue_text, enqueue_audio = None, []
                    continue

                # Report at the beginning of the next text or at the end of the session
                if sentence_type is not SentenceType.MIDDLE:
                    if self.report_on_last:
                        # Accumulation mode: for those with only one voice stream throughout the journeyTTS（Likeseed-tts-2.0）
                        # FIRSTOnly text is recorded, audio accumulates, onlyLASTIt's time to report.
                        if text:
                            enqueue_text = text
                        if sentence_type == SentenceType.LAST:
                            enqueue_tts_report(self.conn, enqueue_text, enqueue_audio)
                            enqueue_audio = []
                            enqueue_text = None
                    else:
                        # Non-cumulative mode: individual sentences reported separately
                        if enqueue_text is not None:
                            enqueue_tts_report(self.conn, enqueue_text, enqueue_audio)
                        enqueue_audio = []
                        enqueue_text = text

                # Collection of audio data reported
                if isinstance(audio_datas, bytes):
                    enqueue_audio.append(audio_datas)

                # Send Audio
                future = asyncio.run_coroutine_threadsafe(
                    sendAudioMessage(self.conn, sentence_type, audio_datas, text, sentence_id),
                    self.conn.loop,
                )
                future.result()

                # Record output and report
                if self.conn.max_output_size > 0 and text:
                    add_device_output(self.conn.headers.get("device-id"), len(text))

            except Exception as e:
                logger.bind(tag=TAG).error(f"audio_play_priority_thread: {text} {e}")

    async def start_session(self, session_id):
        pass

    async def finish_session(self, session_id):
        pass

    async def close(self):
        """Resource clean-up methodology"""
        self._sentence_text_map.clear()
        self._turn_languages.clear()
        self._turn_voices.clear()
        self.current_turn_language = None
        self.current_turn_voice = None
        if hasattr(self, "ws") and self.ws:
            await self.ws.close()

    # Right quote/Right parenthesis and their corresponding left symbol
    _QUOTE_PAIRS = (
        ("「", "」"),
        ("『", "』"),
        ("“", "”"),
        ('"', '"'),
        ("（", "）"),
        ("《", "》"),
        ("«", "»"),
        ("„", "“"),
        ("【", "】"),
        ("〈", "〉"),
        ("［", "］"),
        ("[", "]"),
    )
    # Note: “ (U+201C) is an opening quote in Chinese but a closing quote in
    # German. Since it cannot be classified unambiguously, handle it
    # conservatively and resolve unmatched quotes during the final flush.
    _CLOSERS = '」』”》）"»“】〉］]'
    _QUOTE_CHARS = "".join(ch for pair in _QUOTE_PAIRS for ch in pair)
    # Commas and colons inside numbers (e.g., 1,280 or 15:30) do not end a sentence.
    _NUMERIC_COMMAS = frozenset(",，")
    _NUMERIC_COLONS = frozenset("：")

    @classmethod
    def _is_numeric_separator(cls, text: str, index: int) -> bool:
        """The commas and colons in the numbers do not stop.

        thousands (%)1,280、1, 280）And the moment.15: 30）I'll leave it in the same paragraph. TTS.
        The separator follows behind the number and does not cut the last character before it arrives.
        1,280 Cut "1」; . Only a number will confirm it as a number separator when the latter character arrives.
        """
        if index <= 0 or not text[index - 1].isdigit():
            return False
        ch = text[index]
        if ch not in cls._NUMERIC_COMMAS and ch not in cls._NUMERIC_COLONS:
            return False
        return index + 1 >= len(text) or text[index + 1].isdigit()

    @classmethod
    def _quote_safe_cut(cls, text: str, pos: int, punctuations) -> int:
        """Avoid dividing within quotation marks (e.g. 「わぁ! 」って / “Yes!”He said.

        If the candidate is in the unclosed quotation sign, the candidate will be taken away with the right quote and the end of the sentence.
        or the sentence following the right quotation marks continues and continues until the next mark; both return when unsafe -1, Wait for more text.
        """
        if not any(ch in cls._QUOTE_CHARS for ch in text):
            # The whole text does not contain quotation marks/Brackets: There are no unclosed quotation marks, and right quotation marks are not required to be carried, and the candidate position is always safe.
            return pos
        candidates = [pos] + [
            i
            for i, ch in enumerate(text)
            if i > pos and ch in punctuations and not cls._is_numeric_separator(text, i)
        ]
        for candidate in candidates:
            end = candidate + 1
            carried_closer = False
            while end < len(text) and (
                text[end] in cls._CLOSERS or text[end] in punctuations
            ):
                if text[end] in cls._CLOSERS:
                    carried_closer = True
                end += 1
            segment = text[:end]
            # Quotes (", etc.) are tested by counting differentials; quotation marks (", etc.) are identical"）It's a doll test.
            balanced = True
            for opener, closer in cls._QUOTE_PAIRS:
                n_open = segment.count(opener)
                if opener == closer:
                    if n_open % 2:
                        balanced = False
                        break
                elif n_open > segment.count(closer):
                    balanced = False
                    break
            if not balanced:
                continue
            if carried_closer and (end == len(text) or not text[end].isspace()):
                # The sentence continues after the right quote."…」って、“…”He said, "or I can't see it for now."
                continue
            return end - 1
        return -1

    def _get_segment_text(self) -> Optional[str]:
        # Merge all current text and handle undivided parts
        full_text = "".join(self.tts_text_buff)
        current_text = full_text[self.processed_chars :]  #Location never processed begins

        # Select a different pointer according to whether it is the first sentence Gather.
        punctuations_to_use = (
            self.first_sentence_punctuations
            if self.is_first_sentence
            else self.punctuations
        )

        # Take the earliest legitimate sentence as the cut point
        first_punct_pos = -1
        for i, ch in enumerate(current_text):
            if ch in punctuations_to_use and not self._is_numeric_separator(
                current_text, i
            ):
                first_punct_pos = i
                break

        cut_pos = -1
        if first_punct_pos != -1:
            cut_pos = self._quote_safe_cut(
                current_text, first_punct_pos, punctuations_to_use
            )
        if cut_pos != -1:
            segment_text_raw = current_text[: cut_pos + 1]
            segment_text = textUtils.get_string_no_punctuation_or_emoji(
                segment_text_raw
            )
            self.processed_chars += len(segment_text_raw)  #Update processed character position

            # If the first sentence is the first comma, set the sign toFalse
            if self.is_first_sentence:
                self.is_first_sentence = False

            return segment_text
        else:
            return None

    def _process_audio_file_stream(
        self, tts_file, callback: Callable[[Any], Any]
    ) -> None:
        """Process audio files and convert them to specified formats

        Args:
            tts_file: Audio File Path
            callback: File processing function
        """
        if tts_file.endswith(".p3"):
            #.p3 Inside. 16k/60ms Opus Frame
            with open(tts_file, "rb") as f:
                audio_bytes_to_data_stream(
                    f.read(),
                    file_type="p3",
                    is_opus=self.output_is_opus(),
                    callback=callback,
                    sample_rate=self.conn.sample_rate,
                )
        elif not self.output_is_opus():
            self.audio_to_pcm_data_stream(tts_file, callback=callback)
        else:
            self.audio_to_opus_data_stream(tts_file, callback=callback)

        if (
            self.delete_audio_file
            and tts_file is not None
            and os.path.exists(tts_file)
            and tts_file.startswith(self.output_file)
        ):
            os.remove(tts_file)

    def _process_before_stop_play_files(self, sentence_id=None):
        sentence_id = sentence_id or getattr(self, 'current_sentence_id', None)
        if sentence_id is not None and not self.is_turn_active(sentence_id):
            # We're looking forward to getting rid of all the files, or we'll have a new round. ID Radio
            self.before_stop_play_files.clear()
            return
        for audio_datas, text in self.before_stop_play_files:
            self.tts_audio_queue.put((SentenceType.MIDDLE, audio_datas, text, sentence_id))
        self.before_stop_play_files.clear()
        self.tts_audio_queue.put((SentenceType.LAST, [], None, sentence_id))

    def _process_remaining_text_stream(
        self, opus_handler: Callable[[bytes], None] = None
    ):
        """Handle remaining text and generate voice

        Returns:
            bool: Successfully processed text
        """
        full_text = "".join(self.tts_text_buff)
        remaining_text = full_text[self.processed_chars :]
        if remaining_text:
            segment_text = textUtils.get_string_no_punctuation_or_emoji(remaining_text)
            if segment_text:
                self.to_tts_stream(segment_text, opus_handler=opus_handler)
                self.processed_chars += len(full_text)
                return True
        return False

    def _apply_percentage_params(self, config):
        """By subcategory TTS_PARAM_CONFIG Batch application percentage parameters"""
        for config_key, attr_name, min_val, max_val, base_val, transform in self.TTS_PARAM_CONFIG:
            if config_key in config:
                val = convert_percentage_to_range(config[config_key], min_val, max_val, base_val)
                setattr(self, attr_name, transform(val) if transform else val)

    def _match_stream_text(self, text):
        """Streaming text slider window matching to handle cross-section replacements

        Args:
            text: Text Snippets Entered

        Returns:
            tuple: (peer, remaining prefix to match)
        """
        if not self.correct_words or not text:
            return [text] if text else [], ""

        result = []
        pending = self._pending_prefix
        i = 0

        while i < len(text):
            char = text[i]

            # Try:pending + Current Character Whether to match replacement words
            test_text = pending + char

            matched = False
            # Run all possible replacements
            candidates = self._words_by_first_char.get(pending[0], []) if pending else self._words_by_first_char.get(char, [])
            for key in candidates:
                if test_text == key:
                    # Full match, replace and send
                    result.append(self.correct_words[key])
                    pending = ""
                    matched = True
                    break
                elif key.startswith(test_text):
                    # It's the prefix of the replacement word. Keep waiting.
                    pending = test_text
                    matched = True
                    break

            if matched:
                i += 1
                continue

            # No match for longer words.pending to send
            if pending:
                result.append(pending)
                pending = ""

            # Checks if the current character is the beginning of a replacement word
            if char in self._words_by_first_char:
                pending = char
            else:
                result.append(char)

            i += 1

        return result, pending

    def reset_stream_state(self):
        """Reset flow-processing status to clear residual status at start of session"""
        self._pending_prefix = ""
        # Cleans the encoder for those that do not have a framePCMResidues
        if getattr(self, "opus_encoder", None):
            self.opus_encoder.reset_state()
