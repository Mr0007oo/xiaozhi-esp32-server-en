import os
import uuid
import json
import queue
import asyncio
import traceback
import websockets

from config.logger import setup_logging
from core.utils.util import check_model_key
from core.providers.tts.base import TTSProviderBase
from core.utils.tts import MarkdownCleaner, convert_percentage_to_range
from core.providers.tts.dto.dto import SentenceType, ContentType, InterfaceType


TAG = __name__
logger = setup_logging()

PROTOCOL_VERSION = 0b0001
DEFAULT_HEADER_SIZE = 0b0001

# Message Type:
FULL_CLIENT_REQUEST = 0b0001
AUDIO_ONLY_RESPONSE = 0b1011
FULL_SERVER_RESPONSE = 0b1001
ERROR_INFORMATION = 0b1111

# Message Type Specific Flags
MsgTypeFlagNoSeq = 0b0000  #Non-terminal packet with no sequence
MsgTypeFlagPositiveSeq = 0b1  #Non-terminal packet with sequence > 0
MsgTypeFlagLastNoSeq = 0b10  #last packet with no sequence
MsgTypeFlagNegativeSeq = 0b11  #Payload contains event number (int32)
MsgTypeFlagWithEvent = 0b100
# Message Serialization
NO_SERIALIZATION = 0b0000
JSON = 0b0001
# Message Compression
COMPRESSION_NO = 0b0000
COMPRESSION_GZIP = 0b0001

EVENT_NONE = 0
EVENT_Start_Connection = 1

EVENT_FinishConnection = 2

EVENT_ConnectionStarted = 50  #Successfully established company

EVENT_ConnectionFailed = 51  #Company failure (possibly uncertified)

EVENT_ConnectionFinished = 52  #Connection End

# Line UpSessionEvents
EVENT_StartSession = 100
EVENT_CancelSession = 101
EVENT_FinishSession = 102
# DownSessionEvents
EVENT_SessionStarted = 150
EVENT_SessionCanceled = 151
EVENT_SessionFinished = 152

EVENT_SessionFailed = 153

# Common events in previous rows
EVENT_TaskRequest = 200

# DownTTSEvents
EVENT_TTSSentenceStart = 350

EVENT_TTSSentenceEnd = 351

EVENT_TTSResponse = 352


class Header:
    def __init__(
        self,
        protocol_version=PROTOCOL_VERSION,
        header_size=DEFAULT_HEADER_SIZE,
        message_type: int = 0,
        message_type_specific_flags: int = 0,
        serial_method: int = NO_SERIALIZATION,
        compression_type: int = COMPRESSION_NO,
        reserved_data=0,
    ):
        self.header_size = header_size
        self.protocol_version = protocol_version
        self.message_type = message_type
        self.message_type_specific_flags = message_type_specific_flags
        self.serial_method = serial_method
        self.compression_type = compression_type
        self.reserved_data = reserved_data

    def as_bytes(self) -> bytes:
        return bytes(
            [
                (self.protocol_version << 4) | self.header_size,
                (self.message_type << 4) | self.message_type_specific_flags,
                (self.serial_method << 4) | self.compression_type,
                self.reserved_data,
            ]
        )


class Optional:
    def __init__(
        self, event: int = EVENT_NONE, sessionId: str = None, sequence: int = None
    ):
        self.event = event
        self.sessionId = sessionId
        self.errorCode: int = 0
        self.connectionId: str | None = None
        self.response_meta_json: str | None = None
        self.sequence = sequence

    # Convert byte Series
    def as_bytes(self) -> bytes:
        option_bytes = bytearray()
        if self.event != EVENT_NONE:
            option_bytes.extend(self.event.to_bytes(4, "big", signed=True))
        if self.sessionId is not None:
            session_id_bytes = str.encode(self.sessionId)
            size = len(session_id_bytes).to_bytes(4, "big", signed=True)
            option_bytes.extend(size)
            option_bytes.extend(session_id_bytes)
        if self.sequence is not None:
            option_bytes.extend(self.sequence.to_bytes(4, "big", signed=True))
        return option_bytes


class Response:
    def __init__(self, header: Header, optional: Optional):
        self.optional = optional
        self.header = header
        self.payload: bytes | None = None

    def __str__(self):
        return super().__str__()


class TTSProvider(TTSProviderBase):
    def __init__(self, config, delete_audio_file):
        super().__init__(config, delete_audio_file)
        self.ws = None
        self.interface_type = InterfaceType.DUAL_STREAM
        self._monitor_task = None  #Listening Task Reference
        self._pending_prefix = ""
        self.appId = config.get("appid")
        self.access_token = config.get("access_token")
        self.cluster = config.get("cluster")
        self.resource_id = config.get("resource_id")
        self.resource_type = True if self.resource_id == "seed-tts-2.0" else False
        self.report_on_last = self.resource_type
        self.activate_session = False
        if config.get("private_voice"):
            self.voice = config.get("private_voice")
        else:
            self.voice = config.get("speaker")

        # Default audio_params Configure
        default_audio_params = {
            "speech_rate": 0,
            "loudness_rate": 0
        }

        # Default additions Configure
        default_additions = {
            "aigc_metadata": {},
            "cache_config": {},
            "post_process": {
                "pitch": 0
            }
        }

        # Default mix_speaker Configure
        default_mix_speaker = {}

        # Merge User Configuration
        self.audio_params = {**default_audio_params, **config.get("audio_params", {})}
        self.additions = {**default_additions, **config.get("additions", {})}
        self.mix_speaker = {**default_mix_speaker, **config.get("mix_speaker", {})}

        # Apply percentage adjustment (if any), otherwise use the public configuration
        if "ttsVolume" in config:
            self.audio_params["loudness_rate"] = int(convert_percentage_to_range(
                config["ttsVolume"], min_val=-50, max_val=100, base_val=0
            ))

        if "ttsRate" in config:
            self.audio_params["speech_rate"] = int(convert_percentage_to_range(
                config["ttsRate"], min_val=-50, max_val=100, base_val=0
            ))

        if "ttsPitch" in config:
            self.additions["post_process"]["pitch"] = int(convert_percentage_to_range(
                config["ttsPitch"], min_val=-12, max_val=12, base_val=0
            ))

        self.ws_url = config.get("ws_url")
        self.authorization = config.get("authorization")
        self.header = {"Authorization": f"{self.authorization}{self.access_token}"}
        enable_ws_reuse_value = config.get("enable_ws_reuse", True)
        self.enable_ws_reuse = False if str(enable_ws_reuse_value).lower() == 'false' else True
        self.tts_text = ""

        model_key_msg = check_model_key("TTS", self.access_token)
        if model_key_msg:
            logger.bind(tag=TAG).error(model_key_msg)

    async def open_audio_channels(self, conn):
        try:
            await super().open_audio_channels(conn)
        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to open audio channels: {str(e)}")
            self.ws = None
            raise

    async def _ensure_connection(self):
        """Create NewWebSocketConnect and start listening missions (first time only)"""
        try:
            if self.ws and self.ws.close_code is None:
                if self.enable_ws_reuse:
                    logger.bind(tag=TAG).debug(f"Use existing links...")
                    # start_session The old wiretaps have just been cancelled, and the reusable branch has to be replaced or nobody else. recv()
                    if self._monitor_task is None or self._monitor_task.done():
                        self._monitor_task = asyncio.create_task(
                            self._start_monitor_tts_response()
                        )
                    return self.ws
                else:
                    try:
                        await self.finish_connection()
                    except:
                        pass
            logger.bind(tag=TAG).debug("Start New Connection...")

            # Cancel old listening tasks before creating new connections
            await self._cancel_monitor_task()

            ws_header = {
                "X-Api-App-Key": self.appId,
                "X-Api-Access-Key": self.access_token,
                "X-Api-Resource-Id": self.resource_id,
                "X-Api-Connect-Id": uuid.uuid4(),
            }
            self.ws = await websockets.connect(
                self.ws_url, additional_headers=ws_header, max_size=1000000000
            )
            logger.bind(tag=TAG).debug("WebSocketConnection established successfully")
            
            # After the connection is successfully established, start the listening mission
            if self._monitor_task is None or self._monitor_task.done():
                logger.bind(tag=TAG).debug("Start listening mission...")
                self._monitor_task = asyncio.create_task(self._start_monitor_tts_response())
            
            return self.ws
        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to create connection: {str(e)}")
            self.ws = None
            raise
    
    async def finish_connection(self):
        """Send FinishConnection Event, waiting for service to return EVENT_ConnectionFinished"""
        try:
            if self.ws:
                logger.bind(tag=TAG).debug("Start closing connection...")
                header = Header(
                    message_type=FULL_CLIENT_REQUEST,
                    message_type_specific_flags=MsgTypeFlagWithEvent,
                    serial_method=JSON,
                ).as_bytes()
                optional = Optional(event=EVENT_FinishConnection).as_bytes()
                payload = str.encode("{}")
                await self.send_event(self.ws, header, optional, payload)
        except:
            pass

    def tts_text_priority_thread(self):
        """Volcanic engine two-streamTTSText processing threads"""
        while not self.conn.stop_event.is_set():
            try:
                message = self.tts_text_queue.get(timeout=1)

                # The old news can't be canceled./End of new sessions already started.
                if message.sentence_id != self.conn.sentence_id:
                    continue

                if self.conn.client_abort:
                    try:
                        logger.bind(tag=TAG).info("Interrupted message received. Over.TTSText Processing Liner")
                        if self.activate_session:
                            asyncio.run_coroutine_threadsafe(
                                self.cancel_session(message.sentence_id),
                                loop=self.conn.loop,
                            )
                        if not self.enable_ws_reuse:
                            asyncio.run_coroutine_threadsafe(
                                self.finish_connection(),
                                loop=self.conn.loop,
                            )
                        continue
                    except Exception as e:
                        logger.bind(tag=TAG).error(f"CancelTTSSession failed: {str(e)}")
                        continue

                logger.bind(tag=TAG).debug(
                    f"Received TTS task: {message.sentence_type.name}, {message.content_type.name}, session ID: {message.sentence_id}"
                )

                if message.sentence_type == SentenceType.FIRST:
                    # Initializing parameters
                    try:
                        if not getattr(self.conn, "sentence_id", None):
                            self.conn.sentence_id = uuid.uuid4().hex
                            logger.bind(tag=TAG).debug(f"Automatically generate new SessionID: {self.conn.sentence_id}")

                        # Just build a company. Sessions will be opened when text arrives.
                        logger.bind(tag=TAG).debug("Ready.TTSConnect (session not opened)...")
                        if self.activate_session:
                            future = asyncio.run_coroutine_threadsafe(
                                self.close(),
                                loop=self.conn.loop,
                            )
                            future.result(timeout=self.tts_timeout)
                        # Old listening tasks stopped and reset Device
                        self.reset_stream_state()
                        future = asyncio.run_coroutine_threadsafe(
                            self._ensure_connection(),
                            loop=self.conn.loop,
                        )
                        future.result(timeout=self.tts_timeout)
                        self.before_stop_play_files.clear()
                        logger.bind(tag=TAG).debug("TTSConnection ready.")
                    except Exception as e:
                        logger.bind(tag=TAG).error(f"Ready.TTSConnection failed: {str(e)}")

                elif ContentType.TEXT == message.content_type:
                    if message.content_detail:
                        try:
                            logger.bind(tag=TAG).debug(
                                f"Start SendingTTSText: {message.content_detail}"
                            )
                            future = asyncio.run_coroutine_threadsafe(
                                self.text_to_speak(message.content_detail, None, message.sentence_id),
                                loop=self.conn.loop,
                            )
                            future.result(timeout=self.tts_timeout)
                        except Exception as e:
                            logger.bind(tag=TAG).error(f"SendTTSText Failed: {str(e)}")
                            continue

                elif ContentType.FILE == message.content_type:
                    logger.bind(tag=TAG).info(
                        f"Add audio file to playlist: {message.content_file}"
                    )
                    if message.content_file and os.path.exists(message.content_file):
                        # File audio data first
                        self._process_audio_file_stream(message.content_file, callback=lambda audio_data: self.handle_audio_file(audio_data, message.content_detail))
                if message.sentence_type == SentenceType.LAST:
                    try:
                        logger.bind(tag=TAG).debug("Start EndTTSSession...")
                        # End-of-word replacement slipwindow residuals
                        if self._pending_prefix:
                            future = asyncio.run_coroutine_threadsafe(
                                self.text_to_speak(
                                    self._pending_prefix, None, message.sentence_id
                                ),
                                loop=self.conn.loop,
                            )
                            future.result(timeout=self.tts_timeout)
                        if self.activate_session:
                            # End session;LAST Release with connection by listening task in SessionFinished Reprocessing
                            future = asyncio.run_coroutine_threadsafe(
                                self.finish_session(message.sentence_id),
                                loop=self.conn.loop,
                            )
                            future.result(timeout=self.tts_timeout)
                        else:
                            # Session not opened, no SessionFinished Event has to end itself
                            self._process_before_stop_play_files(message.sentence_id)
                            if not self.enable_ws_reuse:
                                future = asyncio.run_coroutine_threadsafe(
                                    self.finish_connection(),
                                    loop=self.conn.loop,
                                )
                                future.result(timeout=self.tts_timeout)
                    except Exception as e:
                        logger.bind(tag=TAG).error(f"EndTTSSession failed: {str(e)}")
                        continue

            except queue.Empty:
                continue
            except Exception as e:
                logger.bind(tag=TAG).error(
                    f"Failed to process TTS text: {str(e)}, type: {type(e).__name__}, traceback: {traceback.format_exc()}"
                )
                continue

    async def text_to_speak(self, text, _, sentence_id=None):
        """Send text toTTSServices"""
        if sentence_id is None:
            sentence_id = getattr(self, "current_sentence_id", None)
        if not self.is_turn_active(sentence_id):
            return
        try:
            # FilterMarkdown
            filtered_text = MarkdownCleaner.clean_markdown(text)

            if filtered_text:
                # Use a slide window to match replacement words for processing cross-sessions
                confirmed_texts, self._pending_prefix = self._match_stream_text(filtered_text)
                confirmed_texts = [txt for txt in confirmed_texts if txt]
                if not confirmed_texts:
                    return

                # Open session only when text is available
                if not self.activate_session:
                    await self.start_session(sentence_id)
                    # It may have been changed during the meeting./Interrupted.
                    if not self.is_turn_active(sentence_id):
                        return

                # Send each defined text clip
                for txt in confirmed_texts:
                    if self.ws:
                        if not self.is_turn_active(sentence_id):
                            return
                        await self.send_text(self.voice, txt, sentence_id)

            return
        except Exception as e:
            logger.bind(tag=TAG).error(f"SendTTSText Failed: {str(e)}")
            if self.ws:
                try:
                    await self.ws.close()
                except:
                    pass
                self.ws = None
            raise

    async def start_session(self, session_id):
        if not self.is_turn_active(session_id):
            return
        logger.bind(tag=TAG).debug(f"Start Session～～{session_id}")
        try:
            # Waits in the event cycle for the old receiving task to exit and then the shared encoder.
            previous_sentence_id = getattr(self, "current_sentence_id", None)
            await self._cancel_monitor_task(
                keep_connection=self.enable_ws_reuse and not self.activate_session
            )
            if not self.is_turn_active(session_id):
                # Old listening terminated. Activate synchronisation of sign
                self.activate_session = False
                return
            if previous_sentence_id and previous_sentence_id != session_id:
                self.clear_tts_text(previous_sentence_id)
            self.current_sentence_id = session_id
            self.reset_stream_state()

            # Close previous connection when previous session is active
            if self.activate_session:
                await self.close()

            # Ensure connectivity
            await self._ensure_connection()
            # Mark session activated after connection is ready to avoid resetting the logo when the old bug exits
            self.activate_session = True

            header = Header(
                message_type=FULL_CLIENT_REQUEST,
                message_type_specific_flags=MsgTypeFlagWithEvent,
                serial_method=JSON,
            ).as_bytes()
            optional = Optional(
                event=EVENT_StartSession, sessionId=session_id
            ).as_bytes()
            payload = self.get_payload_bytes(
                event=EVENT_StartSession, speaker=self.voice
            )
            await self.send_event(self.ws, header, optional, payload)
            logger.bind(tag=TAG).debug("Session Start request sent")
        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to start session: {str(e)}")
            # Ensuring resource clean-up
            await self.close()
            raise

    async def finish_session(self, session_id):
        if self.conn.client_abort or session_id != self.conn.sentence_id:
            return
        logger.bind(tag=TAG).debug(f"Close Session～～{session_id}")
        try:
            if self.ws:
                header = Header(
                    message_type=FULL_CLIENT_REQUEST,
                    message_type_specific_flags=MsgTypeFlagWithEvent,
                    serial_method=JSON,
                ).as_bytes()
                optional = Optional(
                    event=EVENT_FinishSession, sessionId=session_id
                ).as_bytes()
                payload = str.encode("{}")
                await self.send_event(self.ws, header, optional, payload)
                logger.bind(tag=TAG).debug("Session close request sent")

        except Exception as e:
            logger.bind(tag=TAG).error(f"Closing Session Failed: {str(e)}")
            # Ensuring resource clean-up
            await self.close()
            raise

    async def cancel_session(self,session_id):
        # Interrupted sessions that may fall in a re-wheeled window: demotion cancel real running live sessions
        active_id = getattr(self, "current_sentence_id", None)
        if active_id is not None and session_id != active_id:
            session_id = active_id
        logger.bind(tag=TAG).debug(f"Cancel Session, Release service-end resources～～{session_id}")
        try:
            if self.ws:
                header = Header(
                    message_type=FULL_CLIENT_REQUEST,
                    message_type_specific_flags=MsgTypeFlagWithEvent,
                    serial_method=JSON,
                ).as_bytes()
                optional = Optional(
                    event=EVENT_CancelSession, sessionId=session_id
                ).as_bytes()
                payload = str.encode("{}")
                await self.send_event(self.ws, header, optional, payload)
                logger.bind(tag=TAG).debug("Session cancellation request sent")
        except Exception as e:
            logger.bind(tag=TAG).error(f"Cancel Session Failed: {str(e)}")
            # Ensuring resource clean-up
            await self.close()
            raise

    async def close(self):
        """Resource clean-up methodology"""
        await super().close()
        self.activate_session = False
        await self._cancel_monitor_task()

        if self.ws:
            try:
                await self.ws.close()
            except:
                pass
            self.ws = None

    async def _start_monitor_tts_response(self):
        """ListenTTSResponse - Long run"""
        self.ensure_encoder()
        try:
            while not self.conn.stop_event.is_set():
                try:
                    msg = await self.ws.recv()
                    res = self.parser_response(msg)
                    self.print_response(res, "send_text res:")

                    # Prioritize connection level events
                    if res.optional.event == EVENT_ConnectionFinished:
                        logger.bind(tag=TAG).debug(f"Link closed successfully～～")
                        break

                    # Only handles responses to current active sessions; old session events do not affect the current session activate_session
                    sentence_id = res.optional.sessionId
                    if sentence_id is None:
                        sentence_id = getattr(self, "current_sentence_id", None)
                    event = res.optional.event

                    # Only current active session resets events activate_session, I can't do late meetings.
                    active_session_id = getattr(self, "current_sentence_id", None)
                    if event == EVENT_SessionCanceled:
                        logger.bind(tag=TAG).debug(f"Release service-end resources successfully～～")
                        if sentence_id == active_session_id:
                            self.activate_session = False
                        continue
                    if event == EVENT_SessionFailed:
                        logger.bind(tag=TAG).error(
                            f"TTS Session rejected by service: {sentence_id}"
                        )
                        if sentence_id == active_session_id:
                            self.activate_session = False
                        continue
                    if event == EVENT_SessionFinished:
                        logger.bind(tag=TAG).debug(f"End of session～～")
                        if sentence_id == active_session_id:
                            self.activate_session = False
                        if not self.is_turn_active(sentence_id):
                            # Expiry/Interrupted sessions do not flush encoders and do not send LAST
                            continue
                        # The session is over.flushEncoder frame
                        self.opus_encoder.encode_pcm_to_opus_stream(
                            b"", True, self.opus_handler_for_sentence(sentence_id)
                        )
                        self._process_before_stop_play_files(sentence_id)
                        # Send after session without reuse mode FinishConnection
                        if not self.enable_ws_reuse:
                            await self.finish_connection()
                        continue

                    # Audio & Subtitle Event: Discard after break or change
                    if not self.is_turn_active(sentence_id):
                        continue
                    opus_handler = self.opus_handler_for_sentence(sentence_id)

                    if not self.resource_type and event == EVENT_TTSSentenceStart:
                        json_data = json.loads(res.payload.decode("utf-8"))
                        self.tts_text = json_data.get("text", "")
                        logger.bind(tag=TAG).debug(f"Word speech generation starts: {self.tts_text}")
                        # WillTTSReplaced text returned by service returned as original text for subtitle display
                        display_text = self._restore_original_text(self.tts_text)
                        self.tts_audio_queue.put((SentenceType.FIRST, [], display_text, sentence_id))
                    elif (
                        event == EVENT_TTSResponse
                        and res.header.message_type == AUDIO_ONLY_RESPONSE
                    ):
                        # Processseed-tts-2.0Text subtitle
                        if self.resource_type:
                            tts_text = self.get_tts_text(sentence_id)
                            if tts_text:
                                logger.bind(tag=TAG).info(
                                    f"Sentence speech generation succeeded:  {tts_text}"
                                )
                                self.tts_audio_queue.put(
                                    (SentenceType.FIRST, [], tts_text, sentence_id)
                                )
                                self.clear_tts_text(sentence_id)
                        self.opus_encoder.encode_pcm_to_opus_stream(
                            res.payload, False, opus_handler
                        )
                    elif not self.resource_type and event == EVENT_TTSSentenceEnd:
                        logger.bind(tag=TAG).info(f"Sentence speech generation succeeded: {self.tts_text}")
                except websockets.ConnectionClosed:
                    logger.bind(tag=TAG).warning("WebSocketConnection closed")
                    break
                except Exception as e:
                    logger.bind(tag=TAG).error(
                        f"Error in _start_monitor_tts_response: {e}"
                    )
                    traceback.print_exc()
                    break
        finally:
            # Close connection and clear references on exit
            if self.ws and not getattr(self, "_keep_connection_on_cancel", False):
                try:
                    await self.ws.close()
                except:
                    pass
                self.ws = None
            self._monitor_task = None

    async def send_event(
        self,
        ws: websockets.WebSocketClientProtocol,
        header: bytes,
        optional: bytes | None = None,
        payload: bytes = None,
    ):
        try:
            full_client_request = bytearray(header)
            if optional is not None:
                full_client_request.extend(optional)
            if payload is not None:
                payload_size = len(payload).to_bytes(4, "big", signed=True)
                full_client_request.extend(payload_size)
                full_client_request.extend(payload)
            await ws.send(full_client_request)
        except websockets.ConnectionClosed:
            logger.bind(tag=TAG).error(f"ConnectionClosed")
            raise

    async def send_text(self, speaker: str, text: str, session_id):
        header = Header(
            message_type=FULL_CLIENT_REQUEST,
            message_type_specific_flags=MsgTypeFlagWithEvent,
            serial_method=JSON,
        ).as_bytes()
        optional = Optional(event=EVENT_TaskRequest, sessionId=session_id).as_bytes()
        payload = self.get_payload_bytes(
            event=EVENT_TaskRequest, text=text, speaker=speaker
        )
        return await self.send_event(self.ws, header, optional, payload)

    # Read res An array segment String Contents
    def read_res_content(self, res: bytes, offset: int):
        content_size = int.from_bytes(res[offset : offset + 4], "big", signed=True)
        offset += 4
        content = res[offset : offset + content_size].decode('utf-8')
        offset += content_size
        return content, offset

    # Read payload
    def read_res_payload(self, res: bytes, offset: int):
        payload_size = int.from_bytes(res[offset : offset + 4], "big", signed=True)
        offset += 4
        payload = res[offset : offset + payload_size]
        offset += payload_size
        return payload, offset

    def parser_response(self, res) -> Response:
        if isinstance(res, str):
            raise RuntimeError(res)
        response = Response(Header(), Optional())
        # Parsing Results
        # header
        header = response.header
        mask = 0b00001111
        header.protocol_version = res[0] >> 4 & mask
        header.header_size = res[0] & 0x0F
        header.message_type = (res[1] >> 4) & mask
        header.message_type_specific_flags = res[1] & 0x0F
        header.serialization_method = res[2] >> 4
        header.message_compression = res[2] & 0x0F
        header.reserved = res[3]
        #
        offset = header.header_size * 4
        optional = response.optional
        if header.message_type in (FULL_SERVER_RESPONSE, AUDIO_ONLY_RESPONSE):
            # read event
            if header.message_type_specific_flags == MsgTypeFlagWithEvent:
                optional.event = int.from_bytes(
                    res[offset : offset + 4], "big", signed=True
                )
                offset += 4
                if optional.event == EVENT_NONE:
                    return response
                # read connectionId
                elif optional.event == EVENT_ConnectionStarted:
                    optional.connectionId, offset = self.read_res_content(res, offset)
                elif optional.event == EVENT_ConnectionFailed:
                    optional.response_meta_json, offset = self.read_res_content(
                        res, offset
                    )
                elif optional.event in (
                    EVENT_SessionStarted,
                    EVENT_SessionFailed,
                    EVENT_SessionFinished,
                    EVENT_SessionCanceled,
                ):
                    optional.sessionId, offset = self.read_res_content(res, offset)
                    optional.response_meta_json, offset = self.read_res_content(
                        res, offset
                    )
                else:
                    optional.sessionId, offset = self.read_res_content(res, offset)
                    response.payload, offset = self.read_res_payload(res, offset)

        elif header.message_type == ERROR_INFORMATION:
            optional.errorCode = int.from_bytes(
                res[offset : offset + 4], "big", signed=True
            )
            offset += 4
            response.payload, offset = self.read_res_payload(res, offset)
        return response

    async def start_connection(self):
        header = Header(
            message_type=FULL_CLIENT_REQUEST,
            message_type_specific_flags=MsgTypeFlagWithEvent,
        ).as_bytes()
        optional = Optional(event=EVENT_Start_Connection).as_bytes()
        payload = str.encode("{}")
        return await self.send_event(self.ws, header, optional, payload)

    def print_response(self, res, tag_msg: str):
        logger.bind(tag=TAG).debug(f"===>{tag_msg} header:{res.header.__dict__}")
        logger.bind(tag=TAG).debug(f"===>{tag_msg} optional:{res.optional.__dict__}")

    def get_payload_bytes(
        self,
        uid="1234",
        event=EVENT_NONE,
        text="",
        speaker="",
        audio_format="pcm",
    ):
        # Synchronize to upstream by connection to current sampling rate
        if getattr(self, "conn", None) is not None:
            self.audio_params["sample_rate"] = self.conn.sample_rate
        # Build req_params
        req_params = {
            "text": text,
            "speaker": speaker,
            "audio_params": {**self.audio_params, "format": audio_format},
            "additions": json.dumps(self.additions)
        }
        
        # If there is. mix_speaker Configure, Add to req_params
        if self.mix_speaker:
            req_params["mix_speaker"] = self.mix_speaker

        return str.encode(
            json.dumps(
                {
                    "user": {"uid": uid},
                    "event": event,
                    "namespace": "BidirectionalTTS",
                    "req_params": req_params
                }
            )
        )

    async def _cancel_monitor_task(self, keep_connection=False):
        """Cancel listening assignments"""
        self._keep_connection_on_cancel = keep_connection
        if self._monitor_task and not self._monitor_task.done():
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
            except Exception as e:
                logger.bind(tag=TAG).warning(f"Uninterviewed task error: {e}")
        self._monitor_task = None
        self._keep_connection_on_cancel = False

    def to_tts(self, text: str) -> list:
        """Non-flow generation of audio data to generate audio and test scenes
        Args:
            text: Text to convert
        Returns:
            list: Audio Data List
        """
        self.ensure_encoder()
        # Temporary encoder, no monitor Share
        enc = self._new_encoder()
        try:
            # Create Event Cycle
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            # Generate SessionID
            session_id = uuid.uuid4().__str__().replace("-", "")

            # Store Audio Data
            audio_data = []

            async def _generate_audio():
                # Create newWebSocketConnection
                ws_header = {
                    "X-Api-App-Key": self.appId,
                    "X-Api-Access-Key": self.access_token,
                    "X-Api-Resource-Id": self.resource_id,
                    "X-Api-Connect-Id": uuid.uuid4(),
                }
                ws = await websockets.connect(
                    self.ws_url, additional_headers=ws_header, max_size=1000000000
                )

                try:
                    # Start Session
                    header = Header(
                        message_type=FULL_CLIENT_REQUEST,
                        message_type_specific_flags=MsgTypeFlagWithEvent,
                        serial_method=JSON,
                    ).as_bytes()
                    optional = Optional(
                        event=EVENT_StartSession, sessionId=session_id
                    ).as_bytes()
                    payload = self.get_payload_bytes(
                        event=EVENT_StartSession, speaker=self.voice
                    )
                    await self.send_event(ws, header, optional, payload)

                    # Send Text
                    header = Header(
                        message_type=FULL_CLIENT_REQUEST,
                        message_type_specific_flags=MsgTypeFlagWithEvent,
                        serial_method=JSON,
                    ).as_bytes()
                    optional = Optional(
                        event=EVENT_TaskRequest, sessionId=session_id
                    ).as_bytes()
                    payload = self.get_payload_bytes(
                        event=EVENT_TaskRequest, text=text, speaker=self.voice
                    )
                    await self.send_event(ws, header, optional, payload)

                    # Send End Session Request
                    header = Header(
                        message_type=FULL_CLIENT_REQUEST,
                        message_type_specific_flags=MsgTypeFlagWithEvent,
                        serial_method=JSON,
                    ).as_bytes()
                    optional = Optional(
                        event=EVENT_FinishSession, sessionId=session_id
                    ).as_bytes()
                    payload = str.encode("{}")
                    await self.send_event(ws, header, optional, payload)

                    # Receive Audio Data
                    while True:
                        msg = await ws.recv()
                        res = self.parser_response(msg)

                        if (
                            res.optional.event == EVENT_TTSResponse
                            and res.header.message_type == AUDIO_ONLY_RESPONSE
                        ):
                            enc.encode_pcm_to_opus_stream(
                                res.payload,
                                False,
                                callback=lambda opus_frame: audio_data.append(opus_frame),
                            )
                        elif res.optional.event == EVENT_SessionFinished:
                            # The session is over.flushEncoder frame
                            enc.encode_pcm_to_opus_stream(
                                b"",
                                end_of_stream=True,
                                callback=lambda opus_frame: audio_data.append(opus_frame),
                            )
                            break

                finally:
                    # Clearing resources
                    try:
                        await ws.close()
                    except:
                        pass

            # Run a walk job
            loop.run_until_complete(_generate_audio())
            loop.close()

            return audio_data

        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to generate audio data: {str(e)}")
            return []
