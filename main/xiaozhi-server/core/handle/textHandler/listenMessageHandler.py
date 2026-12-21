import time
import uuid
import asyncio
from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

from core.utils.dialogue import Message
from core.providers.asr.dto.dto import InterfaceType
from core.handle.receiveAudioHandle import startToChat
from core.handle.reportHandle import enqueue_asr_report
from core.handle.sendAudioHandle import send_stt_message, send_tts_message
from core.handle.textMessageHandler import TextMessageHandler
from core.handle.textMessageType import TextMessageType
from core.utils.util import remove_punctuation_and_length
from core.providers.tts.dto.dto import ContentType, TTSMessageDTO, SentenceType


TAG = __name__

class ListenTextMessageHandler(TextMessageHandler):
    """ListenMessage Processor"""

    @property
    def message_type(self) -> TextMessageType:
        return TextMessageType.LISTEN

    async def handle(self, conn: "ConnectionHandler", msg_json: Dict[str, Any]) -> None:
        if "mode" in msg_json:
            conn.client_listen_mode = msg_json["mode"]
            conn.logger.bind(tag=TAG).debug(
                f"Client Sound Picker Mode: {conn.client_listen_mode}"
            )
        if msg_json["state"] == "start":
            # Device to remove audio from play mode,Clear all audio status and buffer zones
            conn.discard_queued_audio()
            conn.reset_audio_states()
        elif msg_json["state"] == "stop":
            if conn.asr is None:
                conn.mark_pending_voice_stop()
                # Only confirm failure to prompt, load not hint
                if conn._asr_load_failed:
                    await conn._notice_asr_unavailable()
                return

            conn.client_voice_stop = True
            if conn.asr.interface_type == InterfaceType.STREAM:
                # Send End Request in Stream Mode
                asyncio.create_task(conn.asr._send_stop_request())
            else:
                # Non-flow mode: Direct triggerASRIdentification
                if len(conn.asr_audio) > 0:
                    asr_audio_task = conn.asr_audio.copy()
                    conn.reset_audio_states()

                    if len(asr_audio_task) > 0:
                        await conn.asr.handle_voice_stop(conn, asr_audio_task)
        elif msg_json["state"] == "detect":
            conn.client_have_voice = False
            conn.reset_audio_states()
            if "text" in msg_json:
                conn.last_activity_time = time.time() * 1000
                original_text = msg_json["text"]  #Keep original text
                filtered_len, filtered_text = remove_punctuation_and_length(
                    original_text
                )

                # Check if it's a device call. [device_call]
                if original_text.startswith("[device_call]"):
                    # Ripping tag Text after
                    call_text = original_text[len("[device_call]"):].strip()
                    conn.logger.bind(tag=TAG).info(f"Device call order received.: {call_text}")

                    # Mark as call mode
                    conn.incoming_call = True

                    # Ready to start a new session
                    conn.sentence_id = uuid.uuid4().hex

                    await send_stt_message(conn, call_text)

                    # WaitttsInitialize, wait at most3sec
                    start_time = time.time()
                    while time.time() - start_time < 3:
                        if conn.tts:
                            break
                        await asyncio.sleep(0.1)

                    if conn.tts:
                        conn.tts.store_tts_text(conn.sentence_id, call_text)
                        conn.tts.tts_text_queue.put(TTSMessageDTO(sentence_id=conn.sentence_id, sentence_type=SentenceType.FIRST, content_type=ContentType.ACTION))
                        conn.tts.tts_one_sentence(conn, ContentType.TEXT, content_detail=call_text)
                        conn.tts.tts_text_queue.put(TTSMessageDTO(sentence_id=conn.sentence_id, sentence_type=SentenceType.LAST, content_type=ContentType.ACTION))

                    # Add to the conversation history so that the model understands the context
                    conn.dialogue.put(Message(role="assistant", content=call_text))
                    return

                # Identification of whether it's a wake-up call.
                is_wakeup_words = filtered_text in conn.config.get("wakeup_words")
                # Whether to open a wake-up call
                enable_greeting = conn.config.get("enable_greeting", True)

                if is_wakeup_words and not enable_greeting:
                    # If it's a wake-up call and it's off, you don't have to answer.
                    await send_stt_message(conn, original_text)
                    await send_tts_message(conn, "stop", None)
                    conn.client_is_speaking = False
                elif is_wakeup_words:
                    conn.just_woken_up = True
                    # Report plain text data (repeated)ASRReporting function but no audio data)
                    enqueue_asr_report(conn, filtered_text, [])
                    await startToChat(conn, filtered_text)
                else:
                    conn.just_woken_up = True
                    # Report plain text data (repeated)ASRReporting function but no audio data)
                    enqueue_asr_report(conn, original_text, [])
                    # Otherwise, I need it.LLMReply to text
                    await startToChat(conn, original_text)