import time
import json
import uuid
import random
import asyncio
from typing import TYPE_CHECKING
from config.logger import setup_logging

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.utils.dialogue import Message
from core.providers.tts.dto.dto import SentenceType
from core.utils.wakeup_word import WakeupWordsConfig
from core.handle.sendAudioHandle import sendAudioMessage, send_tts_message
from core.handle.reportHandle import pcm_to_wav
from core.providers.tools.device_mcp import (
    MCPClient,
    send_mcp_initialize_message,
    send_mcp_tools_list_request,
)
from core.utils.util import (
    audio_file_to_wav_bytes,
    audio_to_conn_data,
    audio_to_data,
    opus_datas_to_wav_bytes,
    remove_punctuation_and_length,
)

TAG = __name__
_wakeup_logger = setup_logging()

WAKEUP_CONFIG = {
    "refresh_time": 10,
    "responses": [
        "I've always been there, you speak.",
        "Yes, please.",
        "Please tell me.",
        "Please, I'm listening.",
        "Please speak, I'm ready.",
        "Please say your orders.",
        "I'm listening, please.",
        "May I help you?",
        "I'm here to wait for your instructions.",
    ],
}

# Create a global awakening word configuration manager
wakeup_words_config = WakeupWordsConfig()

# To prevent simultaneous callwakeupWordsResponseThe lock.
_wakeup_response_lock = asyncio.Lock()


async def handleHelloMessage(conn: "ConnectionHandler", msg_json):
    """ProcesshelloMessage"""
    audio_params = msg_json.get("audio_params")
    if audio_params:
        # Only pcm（web Naked) toggle frame; constant sampling ratio configuration
        if str(audio_params.get("format") or "").strip().lower() == "pcm":
            conn.audio_format = "pcm"
            # Echoing the results of the consultations
            conn.welcome_msg = {
                **conn.welcome_msg,
                "audio_params": {
                    **conn.welcome_msg.get("audio_params", {}),
                    "format": "pcm",
                },
            }
            # conn I don't know what to do.open It'll be built in a consultative format.
            if conn.tts is not None and conn.tts.conn is not None:
                conn.tts.ensure_encoder()
    features = msg_json.get("features")
    if features:
        conn.logger.bind(tag=TAG).debug(f"Client Identity: {features}")
        conn.features = features
        if features.get("mcp"):
            conn.logger.bind(tag=TAG).debug("Client supportMCP")
            conn.mcp_client = MCPClient()
        if features.get("aec"):
            conn.logger.bind(tag=TAG).debug("Client enabled service providerAEC")
            conn.client_aec = True

    await conn.websocket.send(json.dumps(conn.welcome_msg))

    # The device waits for the server hello before processing MCP messages.
    if features and features.get("mcp"):
        asyncio.create_task(send_mcp_initialize_message(conn))
        # and advance tools/list, Before the audio stream arrives.
        asyncio.create_task(send_mcp_tools_list_request(conn))


async def checkWakeupWords(conn: "ConnectionHandler", text):
    enable_wakeup_words_response_cache = conn.config[
        "enable_wakeup_words_response_cache"
    ]

    # WaitttsInitialize, wait at most3sec
    start_time = time.time()
    while time.time() - start_time < 3:
        if conn.tts:
            break
        await asyncio.sleep(0.1)
    else:
        return False

    if not enable_wakeup_words_response_cache:
        return False

    _, filtered_text = remove_punctuation_and_length(text)
    if filtered_text not in conn.config.get("wakeup_words"):
        return False

    conn.just_woken_up = True
    await send_tts_message(conn, "start")

    # Get Current Sound
    voice = getattr(conn.tts, "voice", "default")
    if not voice:
        voice = "default"

    # Get Awakening Reply Configuration
    response = wakeup_words_config.get_wakeup_response(voice)
    if not response or not response.get("file_path"):
        response = {
            "voice": "default",
            "file_path": "config/assets/wakeup_words_short.wav",
            "time": 0,
            "text": "I'm here!",
        }

    # Frame by connection format:pcm Out conn.sample_rate Naked.opus Out opus Frame
    audio_packets = await audio_to_conn_data(conn, response.get("file_path"))
    # Play a wake-up call
    conn.client_abort = False

    # Treat a wake-up call as a new session and generate a new one sentence_id, Ensure flow controller reset
    conn.sentence_id = str(uuid.uuid4().hex)

    # Supplementary dialogue
    conn.dialogue.put(Message(role="assistant", content=response.get("text")))
    conn.logger.bind(tag=TAG).info(f"Play a wake-up call: {response.get('text')}")

    await sendAudioMessage(conn, SentenceType.FIRST, audio_packets, response.get("text"))
    asyncio.create_task(_finish_wakeup_reply(conn))

    # Check if an update is required for a wake-up call
    if time.time() - response.get("time", 0) > WAKEUP_CONFIG["refresh_time"]:
        if not _wakeup_response_lock.locked():
            asyncio.create_task(wakeupWordsResponse(conn))
    return True


async def _finish_wakeup_reply(conn: "ConnectionHandler"):
    """After the sound. stop, Do not block the receiving cycle"""
    try:
        await sendAudioMessage(conn, SentenceType.LAST, [], None)
    except asyncio.CancelledError:
        raise
    except Exception as e:
        conn.logger.bind(tag=TAG).error(f"Failed to wake up word: {e}")


async def wakeupWordsResponse(conn: "ConnectionHandler"):
    if not conn.tts:
        return

    try:
        # Try to get the lock and return if it is not available
        if not await _wakeup_response_lock.acquire():
            return

        # Select a random response from the predefined response list
        result = random.choice(WAKEUP_CONFIG["responses"])
        if not result or len(result) == 0:
            return

        # GenerateTTSAudio
        tts_result = await asyncio.to_thread(conn.tts.to_tts, result)
        if not tts_result:
            return

        # Get Current Sound
        voice = getattr(conn.tts, "voice", "default")

        # File path direct target sampling rate wav, Skip Opus Round trip
        if isinstance(tts_result, str):
            wav_bytes = await asyncio.to_thread(
                audio_file_to_wav_bytes, tts_result, conn.sample_rate
            )
        elif getattr(conn, "audio_format", "opus") == "pcm":
            # PCM Client to_tts Return Naked PCM Frame
            wav_bytes = pcm_to_wav(conn, tts_result, conn.sample_rate)
        else:
            wav_bytes = opus_datas_to_wav_bytes(
                tts_result, sample_rate=conn.sample_rate
            )
        file_path = wakeup_words_config.generate_file_path(voice)
        with open(file_path, "wb") as f:
            f.write(wav_bytes)
        # Update Configuration
        wakeup_words_config.update_wakeup_response(voice, file_path, result)
        # Precode new file, next time wake up direct hit cache
        await audio_to_conn_data(conn, file_path)
    finally:
        # Ensure that locks are released in all circumstances
        if _wakeup_response_lock.locked():
            _wakeup_response_lock.release()


async def preheat_wakeup_audio_cache():
    """Preheat the sound of the word at startup 16k Opus CachePCM Sampling rate unknown, first decoded)"""
    # tts Not initialized, preheat by common tone
    preheat_voices = ["default", "female-shaonv", "male-qn-jingying"]
    fallback_path = "config/assets/wakeup_words_short.wav"
    for voice in preheat_voices:
        file_path = fallback_path
        try:
            response = wakeup_words_config.get_wakeup_response(voice)
            if response and response.get("file_path"):
                file_path = response["file_path"]
            await audio_to_data(file_path, use_cache=True)
        except Exception as e:
            _wakeup_logger.bind(tag=TAG).warning(
                f"Preheat voice={voice} Failed: {e}"
            )
