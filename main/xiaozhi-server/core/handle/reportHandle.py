"""
TTSReporting function integratedConnectionHandlerCategory.

Reporting functions include:
1. Each connected object has its own Queue and processing line Cheng
2. Linking the life cycle of the reported thread to the connected object
3. UseConnectionHandler.enqueue_tts_reportMethod of reporting

For practical implementation, please refer tocore/connection.py.
"""

import time
import json
import opuslib_next
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

from config.manage_api_client import report as manage_report

TAG = __name__


async def report(conn: "ConnectionHandler", chat_type, text, audio_data, report_time):
    """Execute chat record reporting

    Args:
        conn: Connect objects
        chat_type: Type of reporting,1As User(ASR/PCM), 2To the smart body.(TTS), 3Call for tool
        text: Synthetic Text
        audio_data: Audio Datachat_type=1 For Top Line PCM; chat_type=2 Down-line audio, format with connection)
        report_time: Reporting time
    """
    try:
        if audio_data:

            if chat_type == 1:
                wav_data = pcm_to_wav(conn, audio_data)
            elif chat_type == 2:
                if getattr(conn, "audio_format", "opus") == "pcm":
                    wav_data = pcm_to_wav(conn, audio_data, conn.sample_rate)
                else:
                    wav_data = opus_to_wav(conn, audio_data)
            else:
                wav_data = None
        else:
            wav_data = None
        # Execute a walk to report
        await manage_report(
            mac_address=conn.device_id,
            session_id=conn.session_id,
            chat_type=chat_type,
            content=text,
            audio=wav_data,
            report_time=report_time,
        )
    except Exception as e:
        conn.logger.bind(tag=TAG).error(f"Failed to report chat record: {e}")


def pcm_to_wav(conn: "ConnectionHandler", pcm_data, sample_rate: int = 16000):
    """WillPCMConvert Data ToWAVFormatted bytes

    Args:
        conn: Connect objects
        pcm_data: PCMAudio data (possibly list orbytes）
        sample_rate: PCM Sample rate, fixed on top row 16k, TTS Line Down conn.sample_rate

    Returns:
        bytes: WAVAudio data in format
    """
    try:
        # Processing may be a list orbytesYes.PCMData
        if isinstance(pcm_data, list):
            pcm_data_bytes = b"".join(pcm_data)
        else:
            pcm_data_bytes = pcm_data

        if not pcm_data_bytes:
            raise ValueError("It's not working.PCMData")

        # CreateWAVSynchronising folder
        num_samples = len(pcm_data_bytes) // 2  #16-bit samples

        # WAVSynchronising folder
        wav_header = bytearray()
        wav_header.extend(b"RIFF")  #ChunkID
        wav_header.extend((36 + len(pcm_data_bytes)).to_bytes(4, "little"))  #ChunkSize
        wav_header.extend(b"WAVE")  #Format
        wav_header.extend(b"fmt ")  #Subchunk1ID
        wav_header.extend((16).to_bytes(4, "little"))  #Subchunk1Size
        wav_header.extend((1).to_bytes(2, "little"))  #AudioFormat (PCM)
        wav_header.extend((1).to_bytes(2, "little"))  #NumChannels
        wav_header.extend((sample_rate).to_bytes(4, "little"))  #SampleRate
        wav_header.extend((sample_rate * 2).to_bytes(4, "little"))  #ByteRate
        wav_header.extend((2).to_bytes(2, "little"))  #BlockAlign
        wav_header.extend((16).to_bytes(2, "little"))  #BitsPerSample
        wav_header.extend(b"data")  #Subchunk2ID
        wav_header.extend(len(pcm_data_bytes).to_bytes(4, "little"))  #Subchunk2Size

        # Returns fullWAVData
        return bytes(wav_header) + pcm_data_bytes
    except Exception as e:
        conn.logger.bind(tag=TAG).error(f"PCMTurnWAVFailed: {e}", exc_info=True)
        raise


def opus_to_wav(conn: "ConnectionHandler", opus_data):
    """WillOpusConvert Data ToWAVFormatted bytes

    Args:
        conn: Connect objects
        opus_data: OpusAudio data (possibly list orbytes, From TTS Encoder, sampling rate conn.sample_rate）

    Returns:
        bytes: WAVAudio data in format
    """
    # Decoding and WAV Head by connection sampling rate
    sample_rate = getattr(conn, "sample_rate", 16000)
    frame_size = int(sample_rate * 60 / 1000)  #60ms Number of sample points in one frame
    decoder = None
    try:
        decoder = opuslib_next.Decoder(sample_rate, 1)
        pcm_data = []

        if isinstance(opus_data, list):
            for opus_packet in opus_data:
                try:
                    pcm_frame = decoder.decode(opus_packet, frame_size)
                    pcm_data.append(pcm_frame)
                except opuslib_next.OpusError as e:
                    conn.logger.bind(tag=TAG).error(f"OpusDecoding Error: {e}", exc_info=True)
        elif isinstance(opus_data, bytes):
            pcm_frame = decoder.decode(opus_data, frame_size)
            pcm_data.append(pcm_frame)

        if not pcm_data:
            raise ValueError("No valid audio data")

        pcm_data_bytes = b"".join(pcm_data)

        wav_header = bytearray()
        wav_header.extend(b"RIFF")
        wav_header.extend((36 + len(pcm_data_bytes)).to_bytes(4, "little"))
        wav_header.extend(b"WAVE")
        wav_header.extend(b"fmt ")
        wav_header.extend((16).to_bytes(4, "little"))
        wav_header.extend((1).to_bytes(2, "little"))
        wav_header.extend((1).to_bytes(2, "little"))
        wav_header.extend((sample_rate).to_bytes(4, "little"))
        wav_header.extend((sample_rate * 2).to_bytes(4, "little"))
        wav_header.extend((2).to_bytes(2, "little"))
        wav_header.extend((16).to_bytes(2, "little"))
        wav_header.extend(b"data")
        wav_header.extend(len(pcm_data_bytes).to_bytes(4, "little"))

        return bytes(wav_header) + pcm_data_bytes
    finally:
        if decoder is not None:
            try:
                del decoder
            except Exception as e:
                conn.logger.bind(tag=TAG).debug(f"ReleasedecoderError while resource: {e}")


def enqueue_tts_report(conn: "ConnectionHandler", text, opus_data):
    """WillTTSData Add Queue

    Args:
        conn: Connect objects
        text: Synthetic Text
        opus_data: opusAudio Data
    """
    if not conn.read_config_from_api or conn.need_bind or not conn.report_tts_enable:
        return
    if conn.chat_history_conf == 0:
        return
    try:
        # Use Queue to connect objects, transfer text and binary data instead of file paths
        if conn.chat_history_conf == 2:
            conn.report_queue.offer((2, text, opus_data, int(time.time() * 1000)), conn.logger.bind(tag=TAG), context=conn.device_id)
            conn.logger.bind(tag=TAG).debug(
                f"TTSThe data has joined the queue.: {conn.device_id}, Audio Size: {len(opus_data)} "
            )
        else:
            conn.report_queue.offer((2, text, None, int(time.time() * 1000)), conn.logger.bind(tag=TAG), context=conn.device_id)
            conn.logger.bind(tag=TAG).debug(
                f"TTSThe data has joined the queue.: {conn.device_id}, No audio."
            )
    except Exception as e:
        conn.logger.bind(tag=TAG).error(f"AddTTSFailed to report queue: {text}, {e}")


def enqueue_tool_report(conn: "ConnectionHandler", tool_name: str, tool_input: dict, tool_result: str = None, report_tool_call: bool = True):
    """Add tool call data to reporting queue

    Args:
        conn: Connect objects
        tool_name: Tool Name
        tool_input: Tool input parameters
        tool_result: Tool Implementation Results (optional)
        report_tool_call: Whether to report the tool call itself, defaultTrue; Only as for reporting resultsFalse
    """
    if not conn.read_config_from_api or conn.need_bind:
        return
    if conn.chat_history_conf == 0:
        return

    try:
        timestamp = int(time.time() * 1000)

        # Build Tool Call Content
        if report_tool_call:
            tool_text = json.dumps(
                [
                    {
                        "type": "tool",
                        "text": f"{tool_name}({json.dumps(tool_input, ensure_ascii=False)})",
                    }
                ]
            )
            conn.report_queue.offer((3, tool_text, None, timestamp), conn.logger.bind(tag=TAG), context=conn.device_id)

        # Build Tool Result Content
        if tool_result:
            result_display = f'{{"result":"{str(tool_result)}"}}'
            result_content = json.dumps([{"type": "tool_result", "text": result_display}], ensure_ascii=False)
            conn.report_queue.offer((3, result_content, None, timestamp + 1), conn.logger.bind(tag=TAG), context=conn.device_id)
    except Exception as e:
        conn.logger.bind(tag=TAG).error(f"Failed to add tool to queue: {e}")


def enqueue_asr_report(conn: "ConnectionHandler", text, opus_data):
    """WillASRData Add Queue

    Args:
        conn: Connect objects
        text: Synthetic Text
        opus_data: opusAudio Data
    """
    if not conn.read_config_from_api or conn.need_bind or not conn.report_asr_enable:
        return
    if conn.chat_history_conf == 0:
        return
    try:
        # Use Queue to connect objects, transfer text and binary data instead of file paths
        if conn.chat_history_conf == 2:
            conn.report_queue.offer((1, text, opus_data, int(time.time() * 1000)), conn.logger.bind(tag=TAG), context=conn.device_id)
            conn.logger.bind(tag=TAG).debug(
                f"ASRThe data has joined the queue.: {conn.device_id}, Audio Size: {len(opus_data)} "
            )
        else:
            conn.report_queue.offer((1, text, None, int(time.time() * 1000)), conn.logger.bind(tag=TAG), context=conn.device_id)
            conn.logger.bind(tag=TAG).debug(
                f"ASRThe data has joined the queue.: {conn.device_id}, No audio."
            )
    except Exception as e:
        conn.logger.bind(tag=TAG).debug(f"AddASRFailed to report queue: {text}, {e}")
