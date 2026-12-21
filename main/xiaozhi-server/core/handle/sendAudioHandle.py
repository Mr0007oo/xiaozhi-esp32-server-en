import json
import time
import asyncio
import opuslib_next
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.utils import textUtils
from core.utils.util import audio_to_conn_data
from core.providers.tts.dto.dto import SentenceType
from core.utils.audioRateController import AudioRateController

TAG = __name__
AUDIO_FRAME_DURATION = 60  #Audio frame length (ms), and Opus Encode 60ms/Frame Alignment
PRE_BUFFER_COUNT = 2  #Number of unteamed frames sent in the first segment to avoid the drop-in delay of flow control


async def sendAudioMessage(conn: "ConnectionHandler", sentenceType, audios, text, sentence_id=None):
    sentence_id = sentence_id or conn.sentence_id
    # Skip old sentences with audio
    if conn.client_abort or sentence_id != conn.sentence_id:
        return

    if conn.tts.tts_audio_first_sentence:
        conn.logger.bind(tag=TAG).info(f"Send the first voice: {text}")
        conn.tts.tts_audio_first_sentence = False

    if sentenceType == SentenceType.FIRST:
        # Add follow-up messages from the same sentence to the flow control queue and send the rest immediately
        if (
            hasattr(conn, "audio_rate_controller")
            and conn.audio_rate_controller
            and getattr(conn, "audio_flow_control", {}).get("sentence_id")
            == conn.sentence_id
        ):
            conn.audio_rate_controller.add_message(
                lambda: send_tts_message(conn, "sentence_start", text, sentence_id)
            )
        else:
            # New sentence or flow controller not initialized, sent immediately
            await send_tts_message(conn, "sentence_start", text, sentence_id)

    if conn.client_abort or sentence_id != conn.sentence_id:
        return
    await sendAudio(conn, audios)
    if conn.client_abort or sentence_id != conn.sentence_id:
        return
    # Send sentence start message
    if sentenceType is not SentenceType.MIDDLE:
        conn.logger.bind(tag=TAG).info(f"Send Audio Message: {sentenceType}, {text}")

    # Send End Message (if Last Text)
    # The call needs to be maintained.speakingStatus
    if not conn.calling and sentenceType == SentenceType.LAST:
        await send_tts_message(conn, "stop", None, sentence_id)
        if conn.client_abort or sentence_id != conn.sentence_id:
            return
        if conn.close_after_chat:
            await conn.close()


async def _wait_for_audio_completion(conn: "ConnectionHandler"):
    """
    Waiting for the audio queue to be emptied and the pre-buffer package to be played

    Args:
        conn: Connect objects
    """
    if hasattr(conn, "audio_rate_controller") and conn.audio_rate_controller:
        rate_controller = conn.audio_rate_controller
        send_delay_ms = conn.config.get("tts_audio_send_delay", 0)
        conn.logger.bind(tag=TAG).debug(
            f"Waiting for audio to send complete, There's more in the queue. {len(rate_controller.queue)} A bag."
        )
        await rate_controller.queue_empty_event.wait()

        if send_delay_ms > 0:
            # Custom rhythm: waiting for final frame to be played on client
            playback_time = 2 * rate_controller.interval_ms / 1000.0
        else:
            # Default rhythm: Former N The frame pre-buffer has been sent directly and needs to wait for their play to be completed
            playback_time = (PRE_BUFFER_COUNT + 2) * rate_controller.interval_ms / 1000.0
        await asyncio.sleep(playback_time)

        conn.logger.bind(tag=TAG).debug("Audio dispatch complete.")


async def _send_to_mqtt_gateway(
    conn: "ConnectionHandler", opus_packet, timestamp, sequence
):
    """
    Send tape16Byte head.opusPackage tomqtt_gateway, Also Cache Audio forAECProcess
    Args:
        conn: Connect objects
        opus_packet: opusPackage
        timestamp: Timetamp
        sequence: Serial number
    """
    # Server enabledAECCache Down LinePCMAs a reference for elimination
    if conn.client_aec and timestamp > 0:
        if not hasattr(conn, "aec_audio_cache"):
            conn.aec_audio_cache = {}
            conn.aec_audio_cache_time = {}
            conn._send_opus_decoder = opuslib_next.Decoder(16000, 1)
        # DecodingopusYesPCMPost Cache
        pcm_data = conn._send_opus_decoder.decode(bytes(opus_packet), 960)
        conn.aec_audio_cache[timestamp] = bytes(pcm_data)
        conn.aec_audio_cache_time[timestamp] = time.time()

    # YesopusPackage Add16Byte Head
    header = bytearray(16)
    header[0] = 1  #type
    header[2:4] = len(opus_packet).to_bytes(2, "big")  #payload length
    header[4:8] = sequence.to_bytes(4, "big")  #sequence
    header[8:12] = timestamp.to_bytes(4, "big")  #Timetamp
    header[12:16] = len(opus_packet).to_bytes(4, "big")  #opusLength

    # Send a complete package containing the head
    complete_packet = bytes(header) + opus_packet
    await conn.websocket.send(complete_packet)


async def sendAudio(
    conn: "ConnectionHandler", audios, frame_duration=AUDIO_FRAME_DURATION
):
    """
    Send audio packages, use AudioRateController Accurate traffic control

    Args:
        conn: Connect objects
        audios: SingleopusPackage(bytes) or opusPackage List
        frame_duration: Frame length (ms), default global constantAUDIO_FRAME_DURATION
    """
    if audios is None or len(audios) == 0:
        return

    send_delay_ms = conn.config.get("tts_audio_send_delay", 0)
    is_single_packet = isinstance(audios, bytes)

    # Initialization or acquisition RateController
    rate_controller, flow_control = _get_or_create_rate_controller(
        conn, frame_duration, is_single_packet, send_delay_ms
    )

    # Harmonize to List Processing
    audio_list = [audios] if is_single_packet else audios

    # Send audio packages
    await _send_audio_with_rate_control(
        conn, audio_list, rate_controller, flow_control, send_delay_ms
    )


def _get_or_create_rate_controller(
    conn: "ConnectionHandler", frame_duration, is_single_packet, send_delay_ms=0
):
    """
    Get or create RateController and flow_control

    Args:
        conn: Connect objects
        frame_duration: Frame length
        is_single_packet: Whether or not to package modeTrue: TTSFluid Single Package, False: (Bulk packages)
        send_delay_ms: Custom send interval (ms).

    Returns:
        (rate_controller, flow_control)
    """
    # Check if you need to reset the controller.
    need_reset = False

    if not hasattr(conn, "audio_rate_controller"):
        # The controller does not exist and needs to be created
        need_reset = True
    else:
        rate_controller = conn.audio_rate_controller

        # Organisation, Reset
        if (
            not rate_controller.pending_send_task
            or rate_controller.pending_send_task.done()
        ):
            need_reset = True
        # When?sentence_id Change, need to reset
        elif (
            getattr(conn, "audio_flow_control", {}).get("sentence_id")
            != conn.sentence_id
        ):
            need_reset = True

    if need_reset:
        # Create or acquire rate_controller
        if not hasattr(conn, "audio_rate_controller"):
            conn.audio_rate_controller = AudioRateController(
                frame_duration, send_delay=send_delay_ms
            )
        else:
            conn.audio_rate_controller.reset()

        # Initialize flow_control
        conn.audio_flow_control = {
            "packet_count": 0,
            "sequence": 0,
            "sentence_id": conn.sentence_id,
        }

        # Start Backstage Send Cycle
        _start_background_sender(
            conn, conn.audio_rate_controller, conn.audio_flow_control
        )

    return conn.audio_rate_controller, conn.audio_flow_control


def _start_background_sender(conn: "ConnectionHandler", rate_controller, flow_control):
    """
    Start background send loop task

    Args:
        conn: Connect objects
        rate_controller: Speed controller
        flow_control: Fluid status
    """

    async def send_callback(packet):
        # Check to abort
        if conn.client_abort or flow_control["sentence_id"] != conn.sentence_id:
            raise asyncio.CancelledError("Client aborted")

        conn.last_activity_time = time.time() * 1000
        await _do_send_audio(conn, packet, flow_control)

    # Use start_sending Start Backstage Cycle
    rate_controller.start_sending(send_callback)


async def _send_audio_with_rate_control(
    conn: "ConnectionHandler", audio_list, rate_controller, flow_control, send_delay_ms
):
    """
    Use rate_controller Send audio packages

    Args:
        conn: Connect objects
        audio_list: Audio Package List
        rate_controller: Speed controller
        flow_control: Fluid status
        send_delay_ms: Custom send interval (ms).
    """
    for packet in audio_list:
        if conn.client_abort or flow_control["sentence_id"] != conn.sentence_id:
            return

        conn.last_activity_time = time.time() * 1000

        if send_delay_ms > 0:
            # Custom rhythm mode: press all queues send_delay Issue (close pre-buffer)
            rate_controller.add_audio(packet)
        else:
            # Default rhythm mode60ms/Package: Front N The package is pre-buffered and the follow-up team will be pressed by the backstage. interval_ms Stimulation
            if flow_control["packet_count"] < PRE_BUFFER_COUNT:
                await _do_send_audio(conn, packet, flow_control)
            else:
                rate_controller.add_audio(packet)


async def _do_send_audio(conn: "ConnectionHandler", opus_packet, flow_control):
    """
    Execute actual audio dispatch
    """
    if conn.client_abort or flow_control["sentence_id"] != conn.sentence_id:
        return
    packet_index = flow_control.get("packet_count", 0)
    sequence = flow_control.get("sequence", 0)

    if conn.conn_from_mqtt_gateway:
        # Calculating Timetamps (based on playspace)
        start_time = time.time()
        timestamp = int(start_time * 1000) % (2**32)
        await _send_to_mqtt_gateway(conn, opus_packet, timestamp, sequence)
    else:
        # Send directlyopusPackage
        await conn.websocket.send(opus_packet)

    # Update flow state
    flow_control["packet_count"] = packet_index + 1
    flow_control["sequence"] = sequence + 1


async def send_tts_message(conn: "ConnectionHandler", state, text=None, sentence_id=None):
    """Send TTS Status Message"""
    if sentence_id is not None and (conn.client_abort or sentence_id != conn.sentence_id):
        return
    if text is None and state == "sentence_start":
        return
    message = {"type": "tts", "state": state, "session_id": conn.session_id}
    if text is not None:
        message["text"] = textUtils.check_emoji(text)

    # TTSPlay End
    if state == "stop":
        # Save Current sentence_id, To follow up on whether the current rotation is
        current_sentence_id = conn.sentence_id
        # Play tone
        tts_notify = conn.config.get("enable_stop_tts_notify", False)
        if tts_notify:
            stop_tts_notify_voice = conn.config.get(
                "stop_tts_notify_voice", "config/assets/tts_notify.mp3"
            )
            audios = await audio_to_conn_data(conn, stop_tts_notify_voice)
            await sendAudio(conn, audios)
        # Waiting for all audio packages to be sent
        await _wait_for_audio_completion(conn)

        # Check for current rotation
        if current_sentence_id != conn.sentence_id or conn.client_abort:
            return

        # Stop the audio-transmittance cycle (only called when the flow controller is initialized)
        if hasattr(conn, "audio_rate_controller") and conn.audio_rate_controller:
            conn.audio_rate_controller.stop_sending()
        conn.clearSpeakStatus()

    # Send Message to Client
    await conn.websocket.send(json.dumps(message))


async def send_stt_message(conn: "ConnectionHandler", text):
    """Send STT Status Message"""
    end_prompt_str = conn.config.get("end_prompt", {}).get("prompt")
    if end_prompt_str and end_prompt_str == text:
        await send_tts_message(conn, "start")
        return

    # ParsingJSONFormat, extract actual user content
    display_text = text
    try:
        # Try ParsingJSONFormat
        if text.strip().startswith("{") and text.strip().endswith("}"):
            parsed_data = json.loads(text)
            if isinstance(parsed_data, dict) and "content" in parsed_data:
                # If it contains information about the person who spoke.JSONFormat, show onlycontentComponent
                display_text = parsed_data["content"]
                # Handle the connection object.
                if "speaker" in parsed_data:
                    conn.current_speaker = parsed_data["speaker"]
    except (json.JSONDecodeError, TypeError):
        # If not,JSONFormat, use the original text directly
        display_text = text
    stt_text = textUtils.get_string_no_punctuation_or_emoji(display_text)
    await conn.websocket.send(
        json.dumps({"type": "stt", "text": stt_text, "session_id": conn.session_id})
    )
    await send_tts_message(conn, "start")
    # SendstartThe client 's state after message is in the middle of the speech. Sync service-level
    conn.client_is_speaking = True


async def send_display_message(conn: "ConnectionHandler", text):
    """Send a message to the device display."""
    message = {
        "type": "stt",
        "text": text,
        "session_id": conn.session_id
    }
    await conn.websocket.send(json.dumps(message))
