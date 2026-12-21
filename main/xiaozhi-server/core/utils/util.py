import re
import os
import json
import copy
import wave
import struct
import socket
import sys
import asyncio
import threading
import requests
import subprocess
import numpy as np
import opuslib_next
from io import BytesIO
from contextlib import contextmanager
from core.utils.pcm_encoder_utils import PcmFrameEncoder
from pydub import AudioSegment
from typing import Callable, Any, List

TAG = __name__


# Go around. IDE（Trae CN ) Injecting a lean version ffmpeg/ffprobe PATH Placeholder:
# Python Interpretor with directory bin Add PATH Prefix.pydub.utils.which() We'll find it first.
# conda env Full self-hatted, call-end recovery Original PATH, No contamination. import After Global.
# Environmental variables XIAOZHI_PYDUB_OVERRIDE_FFMPEG=0 closes.
#
# Reference Count + Lock: Multi-wire and inbound with Mark original only when you enter the block PATH
# And rewritten,ref_count It will only recover when zero returns. Here. finally No more saving./Restore error
# Result bin Prefix permanent residuals. Avoided. try/finally There's more contracts. thread Cover each other.
_ffmpeg_path_lock = threading.Lock()
_ffmpeg_ref_count = 0
_ffmpeg_original_path: str | None = None


@contextmanager
def _ffmpeg_path_override():
    if os.environ.get("XIAOZHI_PYDUB_OVERRIDE_FFMPEG", "1") != "1":
        yield
        return
    bin_dir = os.path.dirname(sys.executable)
    ffprobe = os.path.join(bin_dir, "ffprobe")
    ffmpeg = os.path.join(bin_dir, "ffmpeg")
    if not (os.path.isfile(ffprobe) or os.path.isfile(ffmpeg)):
        yield
        return

    global _ffmpeg_ref_count, _ffmpeg_original_path
    with _ffmpeg_path_lock:
        if _ffmpeg_ref_count == 0:
            _ffmpeg_original_path = os.environ.get("PATH", "")
            os.environ["PATH"] = bin_dir + os.pathsep + _ffmpeg_original_path
        _ffmpeg_ref_count += 1
    try:
        yield
    finally:
        with _ffmpeg_path_lock:
            _ffmpeg_ref_count -= 1
            if _ffmpeg_ref_count == 0 and _ffmpeg_original_path is not None:
                os.environ["PATH"] = _ffmpeg_original_path
                _ffmpeg_original_path = None


# Delegation util.ffmpeg_path_override, import util Then the caller can be used in one line.
ffmpeg_path_override = _ffmpeg_path_override


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Connect to Google's DNS servers
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception as e:
        return "127.0.0.1"


def is_private_ip(ip_addr):
    """
    Check if an IP address is a private IP address (compatible with IPv4 and IPv6).

    @param {string} ip_addr - The IP address to check.
    @return {bool} True if the IP address is private, False otherwise.
    """
    try:
        # Validate IPv4 or IPv6 address format
        if not re.match(
            r"^(\d{1,3}\.){3}\d{1,3}$|^([0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}$", ip_addr
        ):
            return False  #Invalid IP address format

        # IPv4 private address ranges
        if "." in ip_addr:  #IPv4 address
            ip_parts = list(map(int, ip_addr.split(".")))
            if ip_parts[0] == 10:
                return True  #10.0.0.0/8 range
            elif ip_parts[0] == 172 and 16 <= ip_parts[1] <= 31:
                return True  #172.16.0.0/12 range
            elif ip_parts[0] == 192 and ip_parts[1] == 168:
                return True  #192.168.0.0/16 range
            elif ip_addr == "127.0.0.1":
                return True  #Loopback address
            elif ip_parts[0] == 169 and ip_parts[1] == 254:
                return True  #Link-local address 169.254.0.0/16
            else:
                return False  #Not a private IPv4 address
        else:  #IPv6 address
            ip_addr = ip_addr.lower()
            if ip_addr.startswith("fc00:") or ip_addr.startswith("fd00:"):
                return True  #Unique Local Addresses (FC00::/7)
            elif ip_addr == "::1":
                return True  #Loopback address
            elif ip_addr.startswith("fe80:"):
                return True  #Link-local unicast addresses (FE80::/10)
            else:
                return False  #Not a private IPv6 address

    except (ValueError, IndexError):
        return False  #IP address format error or insufficient segments


def get_ip_info(ip_addr, logger):
    try:
        # Import global cache manager
        from core.utils.cache.manager import cache_manager, CacheType

        # Get first from the cache
        cached_ip_info = cache_manager.get(CacheType.IP_INFO, ip_addr)
        if cached_ip_info is not None:
            return cached_ip_info

        # Cache Pending, CallAPI
        if is_private_ip(ip_addr):
            ip_addr = ""
        url = f"https://whois.pconline.com.cn/ipJson.jsp?json=true&ip={ip_addr}"
        resp = requests.get(url, timeout=5).json()
        ip_info = {"city": resp.get("city")}

        # Save Cache
        cache_manager.set(CacheType.IP_INFO, ip_addr, ip_info)
        return ip_info
    except Exception as e:
        logger.bind(tag=TAG).error(f"Error getting client ip info: {e}")
        return {}


def write_json_file(file_path, data):
    """Write Data JSON Documentation"""
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def remove_punctuation_and_length(text):
    # All-angle and half-angle.UnicodeScope
    full_width_punctuations = (
        "！＂＃＄％＆＇（）＊＋，－。／：；＜＝＞？＠［＼］＾＿｀｛｜｝～"
    )
    half_width_punctuations = r'!"#$%&\'()*+,-./:;<=>?@[\]^_`{|}~'
    space = " "  #Half angle Space
    full_width_space = "　"  #Full Angle Space

    # Remove full and half-angle symbols and spaces
    result = "".join(
        [
            char
            for char in text
            if char not in full_width_punctuations
            and char not in half_width_punctuations
            and char not in space
            and char not in full_width_space
        ]
    )

    if result == "Yeah":
        return 0, ""
    return len(result), result


def check_model_key(modelType, modelKey):
    """Check whether an API key is still set to its placeholder value.

    modelKey may be None or an empty string when the api_key field is not configured.
    (Local LLM configurations may leave it empty; checking ``"你" in None`` would raise an error.)
    This avoids a TypeError that would otherwise turn a missing-configuration error into a provider-construction failure.
    """
    if not modelKey:
        return f"Configuration error: API key for {modelType} is not set"
    if "你" in modelKey or (
        isinstance(modelKey, str) and modelKey.strip().lower().startswith("your ")
    ):
        return f"Configuration error: API key for {modelType} is not set; current value: {modelKey}"
    return None


def parse_string_to_list(value, separator=";"):
    """
    Convert input values to list
    Args:
        value: Enter value, which can be None、String or list
        separator: Separator, default semicolon
    Returns:
        list: processed list
    """
    if value is None or value == "":
        return []
    elif isinstance(value, str):
        return [item.strip() for item in value.split(separator) if item.strip()]
    elif isinstance(value, list):
        return value
    return []


def check_ffmpeg_installed() -> bool:
    """
    Check whether ffmpeg is installed and can be executed in the current environment.

    Returns:
        bool: True if ffmpeg is available.

    Raises:
        ValueError: If ffmpeg is unavailable or a required dependency is missing.
    """
    try:
        # Try running the ffmpeg command.
        result = subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,  # A non-zero exit code raises CalledProcessError.
        )

        output = (result.stdout + result.stderr).lower()
        if "ffmpeg version" in output:
            return True

        # Missing version information is also considered an error.
        raise ValueError("No valid ffmpeg version information was detected.")

    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        # Extract error output
        stderr_output = ""
        if isinstance(e, subprocess.CalledProcessError):
            stderr_output = (e.stderr or "").strip()
        else:
            stderr_output = str(e).strip()

        # Build basic error hint
        error_msg = [
            "❌ Detected ffmpeg Could not run properly.\n",
            "It is recommended that you:",
            "1. Confirm active correctly conda Environment;",
            "2. Check the project installation document and find out how it's working conda Install in the environment ffmpeg.\n",
        ]

        # Add targeted guidance for common errors.
        if "libiconv.so.2" in stderr_output:
            error_msg.append("⚠️ Missing dependency library: libiconv.so.2")
            error_msg.append("To fix this, run in the current conda environment:")
            error_msg.append("   conda install -c conda-forge libiconv\n")
        elif (
            "no such file or directory" in stderr_output
            and "ffmpeg" in stderr_output.lower()
        ):
            error_msg.append("⚠️ The ffmpeg executable was not found.")
            error_msg.append("To fix this, run in the current conda environment:")
            error_msg.append("   conda install -c conda-forge ffmpeg\n")
        else:
            error_msg.append("Error details:")
            error_msg.append(stderr_output or "Unknown error.")

        # Throw detailed anomaly
        raise ValueError("\n".join(error_msg)) from e


def extract_json_from_string(input_string):
    """Extract a JSON object from a string."""
    pattern = r"(\{.*\})"
    match = re.search(pattern, input_string, re.DOTALL)  # Match across lines.
    if match:
        return match.group(1)  # Return the extracted JSON string.
    return None


def audio_to_data_stream(
    audio_file_path, is_opus=True, callback: Callable[[Any], Any] = None, sample_rate=16000, opus_encoder=None
) -> None:
    with _ffmpeg_path_override():
        _audio_to_data_stream_inner(
            audio_file_path, is_opus, callback, sample_rate, opus_encoder
        )


def _audio_to_data_stream_inner(
    audio_file_path, is_opus, callback, sample_rate, opus_encoder
):
    file_type = os.path.splitext(audio_file_path)[1]
    if file_type:
        file_type = file_type.lstrip(".")
    #-nostdin: Avoid ffmpeg Blockage, etc. stdin
    audio = AudioSegment.from_file(
        audio_file_path, format=file_type, parameters=["-nostdin"]
    )
    audio = audio.set_channels(1).set_frame_rate(sample_rate).set_sample_width(2)
    pcm_to_data_stream(audio.raw_data, is_opus, callback, sample_rate, opus_encoder)


async def audio_to_data(
    audio_file_path: str,
    is_opus: bool = True,
    use_cache: bool = True,
    sample_rate: int = 16000,
) -> list[bytes]:
    """
    Convert audio files to lists of Opus/PCM-encoded frames.
    Args:
        audio_file_path: Audio File Path
        is_opus: Conducted or notOpusEncode
        use_cache: Whether to use the cache
        sample_rate: Output Sampling RatePCM Next steps conn.sample_rate (unanimously)
    """
    from core.utils.cache.manager import cache_manager
    from core.utils.cache.config import CacheType

    # Cache key contains mtime and Format/Sample Rate
    try:
        mtime = os.path.getmtime(audio_file_path)
        cache_key = f"{audio_file_path}:{mtime}:{is_opus}:{sample_rate}"
    except OSError:
        cache_key = f"{audio_file_path}:{is_opus}:{sample_rate}"

    # Try to get results from the cache
    if use_cache:
        cached_result = cache_manager.get(CacheType.AUDIO_DATA, cache_key)
        if cached_result is not None:
            return cached_result

    def _sync_audio_to_data():
        # Fetch File Suffix
        file_type = os.path.splitext(audio_file_path)[1]
        if file_type:
            file_type = file_type.lstrip(".")
        # Read audio files,-nostdin Parameters: Do not read data from standard input, otherwiseFFmpegIt'll block.
        with _ffmpeg_path_override():
            audio = AudioSegment.from_file(
                audio_file_path, format=file_type, parameters=["-nostdin"]
            )

        # Mono/Target sampling rate/16bit Small
        audio = audio.set_channels(1).set_frame_rate(sample_rate).set_sample_width(2)

        # Get OriginalPCMData16Small end)
        raw_data = audio.raw_data

        # pcm Mode does not create encoder
        encoder = None
        if is_opus:
            encoder = opuslib_next.Encoder(
                sample_rate, 1, opuslib_next.APPLICATION_AUDIO
            )

        # Encoding parameters
        frame_duration = 60  #60ms per frame
        frame_size = int(sample_rate * frame_duration / 1000)  #Number of samples/Frame

        datas = []
        # Processing all audio data by frame (including the last frame with a possible zero)
        for i in range(0, len(raw_data), frame_size * 2):  #16bit=2bytes/sample
            # Fetch binary data from the current frame
            chunk = raw_data[i : i + frame_size * 2]

            # If there's not enough last frame, make up zero.
            if len(chunk) < frame_size * 2:
                chunk += b"\x00" * (frame_size * 2 - len(chunk))

            if is_opus:
                # Convert to a NumPy array
                np_frame = np.frombuffer(chunk, dtype=np.int16)
                # EncodeOpusData
                frame_data = encoder.encode(np_frame.tobytes(), frame_size)
            else:
                frame_data = chunk if isinstance(chunk, bytes) else bytes(chunk)

            datas.append(frame_data)

        return datas

    loop = asyncio.get_running_loop()
    # Perform synchronized audio processing in a separate thread
    result = await loop.run_in_executor(None, _sync_audio_to_data)

    # Save the result in the cache, using the defined configurationTTL（10min)
    if use_cache:
        cache_manager.set(CacheType.AUDIO_DATA, cache_key, result)

    return result


async def audio_to_conn_data(conn, audio_file_path: str, use_cache: bool = True) -> list[bytes]:
    """Frame by connection format:opus Client 16k Opus The bag.pcm Client conn.sample_rate Naked."""
    is_opus = getattr(conn, "audio_format", "opus") != "pcm"
    return await audio_to_data(
        audio_file_path,
        is_opus=is_opus,
        use_cache=use_cache,
        sample_rate=16000 if is_opus else getattr(conn, "sample_rate", 24000),
    )


def audio_bytes_to_data_stream(
    audio_bytes, file_type, is_opus, callback: Callable[[Any], Any], sample_rate=16000, opus_encoder=None
) -> None:
    """
    Directly convert audio binary data toopus/pcmData, supportwav、mp3、p3
    """
    if file_type == "p3":
        # p3 Containers: frame by frame [1BType, 1BReservations, 2BLength] + 16k/60ms Opus Data
        opus_datas = []
        f = BytesIO(audio_bytes)
        while True:
            header = f.read(4)
            if not header:
                break
            _, _, data_len = struct.unpack(">BBH", header)
            packet = f.read(data_len)
            if len(packet) != data_len:
                raise ValueError(f"p3 Data length does not match: {len(packet)} != {data_len}")
            opus_datas.append(packet)
        # Only 16k opus Clients are free of loss, and the rest is broken. 16k and then reset by connection sampling rate
        if is_opus and sample_rate == 16000:
            for packet in opus_datas:
                callback(packet)
            return
        # Break 16k → Repeat Sample → Renumber by Connection Format
        decoder = opuslib_next.Decoder(16000, 1)
        pcm_data = b"".join(decoder.decode(packet, 960) for packet in opus_datas)
        if sample_rate != 16000:
            pcm_data = AudioSegment(
                data=pcm_data, sample_width=2, frame_rate=16000, channels=1
            ).set_frame_rate(sample_rate).raw_data
        if not is_opus:
            pcm_to_data_stream(pcm_data, False, callback, sample_rate, None)
            return
        # Compiled in connection sampling rate 60ms opus Frame
        encoder = opuslib_next.Encoder(sample_rate, 1, opuslib_next.APPLICATION_AUDIO)
        frame_size = int(sample_rate * 60 / 1000)
        for i in range(0, len(pcm_data), frame_size * 2):
            chunk = pcm_data[i : i + frame_size * 2]
            if len(chunk) < frame_size * 2:
                chunk += b"\x00" * (frame_size * 2 - len(chunk))
            callback(encoder.encode(np.frombuffer(chunk, dtype=np.int16).tobytes(), frame_size))
        return
    else:
        # Other formatspydub
        with _ffmpeg_path_override():
            audio = AudioSegment.from_file(
                BytesIO(audio_bytes), format=file_type, parameters=["-nostdin"]
            )
        audio = audio.set_channels(1).set_frame_rate(sample_rate).set_sample_width(2)
        raw_data = audio.raw_data
        pcm_to_data_stream(raw_data, is_opus, callback, sample_rate, opus_encoder)


def pcm_to_data_stream(raw_data, is_opus=True, callback: Callable[[Any], Any] = None, sample_rate=16000, opus_encoder=None):
    """
    WillPCMData Stream Encoding AsOpusOr directly.PCM

    Args:
        raw_data: PCMOriginal Data
        is_opus: Whether to encode asOpus
        callback: Revert Functions
        sample_rate: Sample Rate
        opus_encoder: Only opus The branch is used,None new at times;PCM Branch Ignore
    """
    if not is_opus:
        PcmFrameEncoder(sample_rate).encode_pcm_to_opus_stream(
            bytes(raw_data), end_of_stream=True, callback=callback
        )
        return

    using_temp_encoder = opus_encoder is None
    if using_temp_encoder:
        encoder = opuslib_next.Encoder(sample_rate, 1, opuslib_next.APPLICATION_AUDIO)

    frame_size = int(sample_rate * 60 / 1000)  #60ms Number of sample points in one frame
    for i in range(0, len(raw_data), frame_size * 2):  #16bit=2bytes/sample
        chunk = raw_data[i : i + frame_size * 2]
        if len(chunk) < frame_size * 2:
            chunk += b"\x00" * (frame_size * 2 - len(chunk))

        if using_temp_encoder:
            np_frame = np.frombuffer(chunk, dtype=np.int16)
            callback(encoder.encode(np_frame.tobytes(), frame_size))
        else:
            is_last = i + frame_size * 2 >= len(raw_data)
            opus_encoder.encode_pcm_to_opus_stream(chunk, end_of_stream=is_last, callback=callback)


def tail_bytes(frames: List[bytes], preroll_ms: int = 600, sample_rate: int = 16000) -> List[bytes]:
    """Keep End preroll_ms milliseconds, press 60ms Retract frame (upline) s16le/mono, Sample rate with parameters)"""
    if preroll_ms <= 0:
        return []
    frame_bytes = sample_rate * 2 * 60 // 1000
    preroll_bytes = sample_rate * 2 * preroll_ms // 1000
    # ceil Prevention preroll_ms<60 Time divided 0（frames[-0:] returns all frames)
    preroll_frames = (preroll_bytes + frame_bytes - 1) // frame_bytes
    tail = frames[-preroll_frames:]
    # Cuts the list directly when frames are consistent, without whole copying
    if all(len(frame) == frame_bytes for frame in tail):
        return tail
    data = b"".join(frames)[-preroll_bytes:]
    return [data[i : i + frame_bytes] for i in range(0, len(data), frame_bytes)]


def opus_datas_to_wav_bytes(opus_datas, sample_rate=16000, channels=1):
    """
    WillopusFrame List Decoding AswavBytestream
    """
    decoder = opuslib_next.Decoder(sample_rate, channels)
    try:
        pcm_datas = []

        frame_duration = 60  #ms
        frame_size = int(sample_rate * frame_duration / 1000)  #960

        for opus_frame in opus_datas:
            # Decoding asPCM（Backbytes, 2Bytes/Sample points)
            pcm = decoder.decode(opus_frame, frame_size)
            pcm_datas.append(pcm)

        pcm_bytes = b"".join(pcm_datas)

        # WritingwavBytestream
        wav_buffer = BytesIO()
        with wave.open(wav_buffer, "wb") as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(2)  #16bit
            wf.setframerate(sample_rate)
            wf.writeframes(pcm_bytes)
        return wav_buffer.getvalue()
    finally:
        if decoder is not None:
            try:
                del decoder
            except Exception:
                pass


def audio_file_to_wav_bytes(audio_file_path, sample_rate=16000):
    """Audio file directly to target sampling rate wav Bytestream, without Opus Decode, avoid damage."""
    file_type = os.path.splitext(audio_file_path)[1]
    if file_type:
        file_type = file_type.lstrip(".")
    with _ffmpeg_path_override():
        audio = AudioSegment.from_file(
            audio_file_path, format=file_type, parameters=["-nostdin"]
        )
    audio = audio.set_channels(1).set_frame_rate(sample_rate).set_sample_width(2)
    buffer = BytesIO()
    audio.export(buffer, format="wav")
    return buffer.getvalue()


def check_vad_update(before_config, new_config):
    if (
        new_config.get("selected_module") is None
        or new_config["selected_module"].get("VAD") is None
    ):
        return False
    update_vad = False
    current_vad_module = before_config["selected_module"]["VAD"]
    new_vad_module = new_config["selected_module"]["VAD"]
    current_vad_type = (
        current_vad_module
        if "type" not in before_config["VAD"][current_vad_module]
        else before_config["VAD"][current_vad_module]["type"]
    )
    new_vad_type = (
        new_vad_module
        if "type" not in new_config["VAD"][new_vad_module]
        else new_config["VAD"][new_vad_module]["type"]
    )
    update_vad = current_vad_type != new_vad_type
    return update_vad


def check_asr_update(before_config, new_config):
    if (
        new_config.get("selected_module") is None
        or new_config["selected_module"].get("ASR") is None
    ):
        return False
    update_asr = False
    current_asr_module = before_config["selected_module"]["ASR"]
    new_asr_module = new_config["selected_module"]["ASR"]

    # If the module name is different, it needs to be updated
    if current_asr_module != new_asr_module:
        return True

    # Compare type if module name is the same
    current_asr_type = (
        current_asr_module
        if "type" not in before_config["ASR"][current_asr_module]
        else before_config["ASR"][current_asr_module]["type"]
    )
    new_asr_type = (
        new_asr_module
        if "type" not in new_config["ASR"][new_asr_module]
        else new_config["ASR"][new_asr_module]["type"]
    )
    update_asr = current_asr_type != new_asr_type
    return update_asr


def filter_sensitive_info(config: dict) -> dict:
    """
    Filter sensitive information in the configuration
    Args:
        config: Original Configure Dictionary
    Returns:
        Filtered Configure Dictionary
    """
    sensitive_keys = [
        "api_key",
        "personal_access_token",
        "access_token",
        "token",
        "secret",
        "access_key_secret",
        "secret_key",
    ]

    def _filter_dict(d: dict) -> dict:
        filtered = {}
        for k, v in d.items():
            if any(sensitive in k.lower() for sensitive in sensitive_keys):
                filtered[k] = "***"
            elif isinstance(v, dict):
                filtered[k] = _filter_dict(v)
            elif isinstance(v, list):
                filtered[k] = [_filter_dict(i) if isinstance(i, dict) else i for i in v]
            elif isinstance(v, str):
                try:
                    json_data = json.loads(v)
                    if isinstance(json_data, dict):
                        filtered[k] = json.dumps(
                            _filter_dict(json_data), ensure_ascii=False
                        )
                    else:
                        filtered[k] = v
                except (json.JSONDecodeError, TypeError):
                    filtered[k] = v
            else:
                filtered[k] = v
        return filtered

    return _filter_dict(copy.deepcopy(config))


def get_vision_url(config: dict) -> str:
    """Access vision URL

    Args:
        config: Configure Dictionary

    Returns:
        str: vision URL
    """
    server_config = config["server"]
    vision_explain = server_config.get("vision_explain", "")
    if "你的" in vision_explain:
        local_ip = get_local_ip()
        port = int(server_config.get("http_port", 8003))
        vision_explain = f"http://{local_ip}:{port}/mcp/vision/explain"
    return vision_explain


def is_valid_image_file(file_data: bytes) -> bool:
    """
    Checks whether the file data is a valid photo format

    Args:
        file_data: Binary data for files

    Returns:
        bool: If valid photo format returnsTrue, Otherwise returnFalse
    """
    # Magic Number of Common Photo Formats (Fullhead)
    image_signatures = {
        b"\xff\xd8\xff": "JPEG",
        b"\x89PNG\r\n\x1a\n": "PNG",
        b"GIF87a": "GIF",
        b"GIF89a": "GIF",
        b"BM": "BMP",
        b"II*\x00": "TIFF",
        b"MM\x00*": "TIFF",
        b"RIFF": "WEBP",
    }

    # Checks whether the header matches any known photo formats
    for signature in image_signatures:
        if file_data.startswith(signature):
            return True

    return False


def sanitize_tool_name(name: str) -> str:
    """Sanitize tool names for OpenAI compatibility."""
    # Support Chinese, letters, numbers, underlineds and hyphens Symbol
    return re.sub(r"[^a-zA-Z0-9_\-\u4e00-\u9fff]", "_", name)


def validate_mcp_endpoint(mcp_endpoint: str) -> bool:
    """
    Validate the MCP endpoint format

    Args:
        mcp_endpoint: MCPEntry point string

    Returns:
        bool: Validity
    """
    #1. Check ifwsStart
    if not mcp_endpoint.startswith("ws"):
        return False

    #2. Check for inclusionkey、callText
    if "key" in mcp_endpoint.lower() or "call" in mcp_endpoint.lower():
        return False

    #3. Check for inclusion/mcp/Text
    if "/mcp/" not in mcp_endpoint:
        return False

    return True

def get_system_error_response(config: dict) -> str:
    """Reply when fetching system error

    Args:
        config: Configure Dictionary

    Returns:
        str: Reply to System Error
    """
    return config.get("system_error_response", "I'm a little busy right now. Please try again later.")