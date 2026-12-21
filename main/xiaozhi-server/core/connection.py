import os
import sys
import copy
import json
import re
import uuid
import time
import queue
import asyncio
import concurrent.futures
import threading
import traceback
import subprocess
import websockets
import opuslib_next
import numpy as np

from core.utils.util import (
    extract_json_from_string,
    check_vad_update,
    check_asr_update,
    filter_sensitive_info,
)
from typing import Dict, Any
from collections import deque
from core.utils.modules_initialize import (
    initialize_modules,
    initialize_tts,
    initialize_asr,
)
from core.handle.reportHandle import report, enqueue_tool_report
from core.utils.report_queue import ReportQueue
from core.providers.tts.default import DefaultTTS
from concurrent.futures import ThreadPoolExecutor
from core.utils.dialogue import Message, Dialogue
from core.providers.asr.dto.dto import InterfaceType
from core.handle.textHandle import handleTextMessage
from core.handle.sendAudioHandle import send_tts_message
from core.providers.tools.unified_tool_handler import UnifiedToolHandler
from plugins_func.loadplugins import auto_import_modules
from plugins_func.register import Action, ActionResponse, all_function_registry, module_func_map
from core.auth import AuthenticationError
from config.config_loader import get_private_config_from_api
from core.providers.tts.dto.dto import ContentType, TTSMessageDTO, SentenceType
from config.logger import setup_logging, build_module_string, create_connection_logger
from config.manage_api_client import DeviceNotFoundException, DeviceBindException, generate_and_save_chat_title
from core.utils.prompt_manager import PromptManager
from core.utils.voiceprint_provider import VoiceprintProvider, UNKNOWN_SPEAKER_NAME
from core.utils.util import get_system_error_response
from core.utils import textUtils


TAG = __name__

# Buffer up to approximately 15 seconds of audio (16 kHz/16-bit mono) while not ready; discard the oldest frames if exceeded.
PENDING_AUDIO_MAX_BYTES = 15 * 32000

# Message sent to the device when ASR could not be loaded
ASR_UNAVAILABLE_NOTICE = "Speech recognition is temporarily unavailable. Please check the server logs."

auto_import_modules("plugins_func.functions")


class TTSException(RuntimeError):
    pass

# direct_answer virtual tool definition
# This is not a real tool; it is a routing mechanism that changes the choice from "call a tool or not" to "which tool to call," preventing smaller models from accidentally invoking real tools.
DIRECT_ANSWER_TOOL = {
    "type": "function",
    "function": {
        "name": "direct_answer",
        "description": "Use this option to reply directly when the user's request does not match any other tool. Put the full reply in the response parameter.",
        "parameters": {
            "type": "object",
            "properties": {
                "response": {
                    "type": "string",
                    "description": "The complete reply to the user",
                },
            },
            "required": ["response"],
        },
    },
}


class ConnectionHandler:
    def __init__(
            self,
            config: Dict[str, Any],
            _vad,
            _asr,
            _llm,
            _memory,
            _intent,
            server=None,
    ):
        self.common_config = config
        self.config = copy.deepcopy(config)
        self.session_id = str(uuid.uuid4())
        self.logger = setup_logging()
        self.server = server  #Keep a reference to the server instance

        self.need_bind = False  #Whether the device needs to be bound
        self.bind_completed_event = asyncio.Event()
        self.bind_code = None  #Device binding verification code
        self.last_bind_prompt_time = 0  #Timestamp (seconds) of the last binding prompt
        self.bind_prompt_interval = 60  #Interval between binding prompts (seconds)

        self.read_config_from_api = self.config.get("read_config_from_api", False)

        self.websocket: websockets.ServerConnection | None = None
        self.headers = None
        self.device_id = None
        self.client_ip = None
        self.prompt = None
        self.welcome_msg = None
        self.max_output_size = 0
        self.chat_history_conf = 0
        self.audio_format = "opus"
        self.sample_rate = 24000  #Downlink sample rate; set from configuration when the connection is established

        # Client state
        self.client_abort = False
        self.client_is_speaking = False
        self.client_listen_mode = "auto"
        self.client_aec = False  #Whether server-side AEC is enabled

        # Thread tasks
        self.loop = None  #Running event loop, obtained in handle_connection
        self.stop_event = threading.Event()
        self.executor = ThreadPoolExecutor(max_workers=5)

        # Add a reporting thread pool
        self.report_queue = ReportQueue()
        self.report_thread = None
        # ASR and TTS reporting can be adjusted here; both are enabled by default.
        self.report_asr_enable = self.read_config_from_api
        self.report_tts_enable = self.read_config_from_api

        # Dependent components
        self.vad = None
        self.asr = None
        self.tts = None
        self._asr = _asr
        self._vad = _vad
        self.llm = _llm
        self.memory = _memory
        self.intent = _intent

        # Manage voiceprint recognition separately for each connection
        self.voiceprint_provider = None

        # VAD-related variables
        self.client_audio_buffer = bytearray()
        self._pcm_odd_logged = False  #Log odd frame lengths only once
        self.client_have_voice = False
        self.client_voice_window = deque(maxlen=5)
        self.first_activity_time = 0.0  #Time of first activity (milliseconds)
        self.last_activity_time = 0.0  #Unified activity timestamp (milliseconds)
        self.vad_last_voice_time = 0.0  #Time the user last spoke (milliseconds)
        self.client_voice_stop = False
        self.last_is_voice = False

        # ASR-related variables
        # A shared local ASR may be used in production, so these variables must not be exposed to the shared ASR.
        # ASR-related variables are therefore defined here as private connection state.
        self.asr_audio = []  #List of PCM frames shared by VAD and ASR
        self.asr_audio_queue = queue.Queue()
        self._asr_ready = False  #Buffer audio frames until ready
        self._asr_load_failed = False  #Initialization failed (as distinct from still loading)
        self._pending_audio_bytes = 0  #Audio bytes buffered before readiness
        self._pending_audio_lock = threading.Lock()
        self._pending_voice_stop = False  #Stop event received before readiness; process recognition once ready
        self.current_speaker = None  #Current speaker display name
        self.introduced_speakers = set()  #Speakers already introduced; include their name only in the first turn
        self.system_introduced_speakers = set()  #Speakers already identified in the system prompt; include identity only on the first turn

        # LLM-related variables
        self.dialogue = Dialogue()

        # TTS-related variables
        self.sentence_id = None
        # Handle a TTS response that contains no text.
        self.tts_MessageText = ""

        # IoT-related variables
        self.iot_descriptors = {}
        self.func_handler = None

        self.cmd_exit = self.config["exit_commands"]

        # Whether to close the connection after the conversation ends
        self.close_after_chat = False
        self.load_function_plugin = False
        self.intent_type = "nointent"

        self.timeout_seconds = (
                int(self.config.get("close_connection_no_voice_time", 120)) + 60
        )  #Add 60 seconds to the original first timeout to provide a second timeout.
        self.timeout_task = None

        #{"mcp":true} indicates that MCP is enabled.
        self.features = None

        # Mark whether the connection came from MQTT.
        self.conn_from_mqtt_gateway = False

        # Initialize the prompt manager.
        self.prompt_manager = PromptManager(self.config, self.logger)

        # Initialize call state.
        self.calling = False
        # Mark whether the current mode is answering an incoming call.
        self.incoming_call = None

    async def handle_connection(self, ws: websockets.ServerConnection):
        try:
            # Get the running event loop (must be in an async context).
            self.loop = asyncio.get_running_loop()

            # Get and validate headers.
            self.headers = dict(ws.request.headers)
            real_ip = self.headers.get("x-real-ip") or self.headers.get(
                "x-forwarded-for"
            )
            if real_ip:
                self.client_ip = real_ip.split(",")[0].strip()
            else:
                self.client_ip = ws.remote_address[0]
            self.logger.bind(tag=TAG).info(
                f"{self.client_ip} conn - Headers: {self.headers}"
            )

            self.device_id = self.headers.get("device-id", None)

            # Authentication succeeded; continue processing.
            self.websocket = ws

            # Check whether this is an MQTT connection.
            request_path = ws.request.path
            self.conn_from_mqtt_gateway = request_path.endswith("?from=mqtt_gateway")
            if self.conn_from_mqtt_gateway:
                self.logger.bind(tag=TAG).info("Connection from: MQTT gateway")

            # Initialize activity timestamps.
            self.first_activity_time = time.time() * 1000
            self.last_activity_time = time.time() * 1000

            # Start the timeout monitoring task.
            self.timeout_task = asyncio.create_task(self._check_timeout())

            # Start the AEC buffer cleanup task.
            self._aec_cache_cleanup_task = asyncio.create_task(self._check_aec_cache_expiry())

            # config is already a connection-level deep copy; a shallow copy only isolates top-level keys.
            self.welcome_msg = {**self.config["xiaozhi"], "session_id": self.session_id}

            # Read the sample rate from the configuration.
            self.sample_rate = self.welcome_msg["audio_params"]["sample_rate"]
            self.logger.bind(tag=TAG).info(f"Configured output audio sample rate: {self.sample_rate}")

            # Initialize configuration and components in the background without blocking the main loop.
            asyncio.create_task(self._background_initialize())

            try:
                async for message in self.websocket:
                    await self._route_message(message)
            except websockets.exceptions.ConnectionClosed:
                self.logger.bind(tag=TAG).info("Client disconnected.")

        except AuthenticationError as e:
            self.logger.bind(tag=TAG).error(f"Authentication failed: {str(e)}")
            return
        except Exception as e:
            stack_trace = traceback.format_exc()
            self.logger.bind(tag=TAG).error(f"Connection error: {str(e)}-{stack_trace}")
            return
        finally:
            try:
                await self._save_and_close(ws)
            except Exception as final_error:
                self.logger.bind(tag=TAG).error(f"Error during final cleanup: {final_error}")
                # Ensure the connection is closed even if saving memory fails.
                try:
                    await self.close(ws)
                except Exception as close_error:
                    self.logger.bind(tag=TAG).error(
                        f"Error while forcibly closing the connection: {close_error}"
                    )

    async def _save_and_close(self, ws):
        """Save memory and close the connection."""
        try:
            # Daemon thread 1: generate a title independently (does not depend on the memory model).
            # Generate a title only when chat_history reporting is enabled on the server;
            # otherwise, the server cannot look up the agent/chat_history by session_id
            # and will raise an "agent not found" error.
            if self.session_id and self.chat_history_conf != 0:
                def generate_title_task():
                    try:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        loop.run_until_complete(
                            generate_and_save_chat_title(self.session_id)
                        )
                    except Exception as e:
                        self.logger.bind(tag=TAG).error(f"Failed to generate title: {e}")
                    finally:
                        try:
                            loop.close()
                        except Exception:
                            pass

                threading.Thread(target=generate_title_task, daemon=True).start()

            # Daemon thread 2: use the legacy memory-saving flow (memory only, no title).
            if self.memory:
                # Save memory asynchronously in a thread pool.
                def save_memory_task():
                    try:
                        # Create a new event loop to avoid conflicts with the main loop.
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        loop.run_until_complete(
                            self.memory.save_memory(
                                self.dialogue.dialogue, self.session_id
                            )
                        )
                    except Exception as e:
                        self.logger.bind(tag=TAG).error(f"Failed to save memory: {e}")
                    finally:
                        try:
                            loop.close()
                        except Exception:
                            pass

                # Start a thread to save memory without waiting for completion.
                threading.Thread(target=save_memory_task, daemon=True).start()
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Failed to save memory: {e}")
        finally:
            # Close the connection immediately without waiting for memory saving to finish.
            try:
                await self.close(ws)
            except Exception as close_error:
                self.logger.bind(tag=TAG).error(
                    f"Failed to close the connection after saving memory: {close_error}"
                )

    async def _discard_message_with_bind_prompt(self):
        """Discard the message and check whether to play the binding prompt."""
        current_time = time.time()
        # Check whether the binding prompt should be played.
        if current_time - self.last_bind_prompt_time >= self.bind_prompt_interval:
            self.last_bind_prompt_time = current_time
            # Reuse the existing binding prompt logic.
            from core.handle.receiveAudioHandle import check_bind_device

            asyncio.create_task(check_bind_device(self))

    async def _route_message(self, message):
        """Route messages."""
        # Allow hello messages through before the binding gate.
        if not self.bind_completed_event.is_set() or self.need_bind:
            if isinstance(message, str) and message.lstrip().startswith("{"):
                try:
                    parsed = json.loads(message)
                except json.JSONDecodeError:
                    parsed = None
                if isinstance(parsed, dict) and parsed.get("type") == "hello":
                    await handleTextMessage(self, message)
                    return

        # Check whether the actual binding status has been obtained.
        if not self.bind_completed_event.is_set():
            # Wait for the actual status to arrive or for the request to time out.
            try:
                await asyncio.wait_for(self.bind_completed_event.wait(), timeout=1)
            except asyncio.TimeoutError:
                # Discard the message if the status is still unavailable after the timeout.
                await self._discard_message_with_bind_prompt()
                return

        # The actual status has arrived; check whether binding is required.
        if self.need_bind:
            # Binding is required; discard the message.
            await self._discard_message_with_bind_prompt()
            return

        # Binding is not required; continue processing the message.

        if isinstance(message, str):
            await handleTextMessage(self, message)
        elif isinstance(message, bytes):
            # Process audio packets from the MQTT gateway.
            if self.conn_from_mqtt_gateway and len(message) >= 16:
                handled = await self._process_mqtt_audio_message(message)
                if handled:
                    return

            # Raw PCM uplink from the web client (16 kHz s16le); skip Opus decoding.
            if self.audio_format == "pcm":
                self._enqueue_pcm_uplink(message)
                return

            # Decode PCM at the entry point to avoid duplicate decoding in VAD and ASR.
            pcm_frame = self._decode_opus_packet(message)
            if pcm_frame:
                self._enqueue_audio_frame(pcm_frame)

    def _enqueue_pcm_uplink(self, pcm_frame: bytes):
        """Validate PCM uplink: trim an odd trailing byte (log once) and discard oversized frames."""
        if not pcm_frame:
            return
        if len(pcm_frame) > 32000:  #About 1 second (16 kHz s16le); larger frames are treated as an abnormal stream.
            self.logger.bind(tag=TAG).warning(
                f"Discarding oversized PCM uplink frame: {len(pcm_frame)}B"
            )
            return
        if len(pcm_frame) % 2:
            if not self._pcm_odd_logged:
                self._pcm_odd_logged = True
                self.logger.bind(tag=TAG).debug("PCM uplink has an odd length; trimming the trailing byte.")
            pcm_frame = pcm_frame[:-1]
            if not pcm_frame:
                return
        self._enqueue_audio_frame(pcm_frame)

    def _enqueue_audio_frame(self, pcm_frame: bytes):
        """Buffer while not ready, keeping only the latest 15 seconds; once ready, hand frames to the consumer thread."""
        if self._asr_ready:
            self.asr_audio_queue.put(pcm_frame)
            return
        with self._pending_audio_lock:
            while self._pending_audio_bytes + len(pcm_frame) > PENDING_AUDIO_MAX_BYTES:
                try:
                    dropped = self.asr_audio_queue.get_nowait()
                except queue.Empty:
                    break
                self._pending_audio_bytes = max(
                    0, self._pending_audio_bytes - len(dropped)
                )
            self.asr_audio_queue.put(pcm_frame)
            self._pending_audio_bytes += len(pcm_frame)

    def _mark_asr_ready(self):
        """Stop buffering and pass queued frames to the consumer thread."""
        with self._pending_audio_lock:
            self._asr_ready = True
            self._pending_audio_bytes = 0

    def discard_queued_audio(self):
        """Discard unconsumed audio frames and any pending stop event."""
        with self._pending_audio_lock:
            while True:
                try:
                    self.asr_audio_queue.get_nowait()
                except queue.Empty:
                    break
            self._pending_audio_bytes = 0
        self._pending_voice_stop = False

    def mark_pending_voice_stop(self):
        """Record a stop event while ASR is not ready and process it once ASR is ready and the buffer is drained."""
        if self._pending_voice_stop:
            return
        self._pending_voice_stop = True
        self.logger.bind(tag=TAG).warning("ASR is not ready; this voice-stop event has been queued.")

    def flush_pending_voice_stop(self):
        """Process one pending stop event after the buffer is drained."""
        if not self._pending_voice_stop or self.asr is None:
            return
        if not self.asr_audio_queue.empty():
            return
        self._pending_voice_stop = False

        if self.asr.interface_type == InterfaceType.STREAM:
            asyncio.run_coroutine_threadsafe(self.asr._send_stop_request(), self.loop)
            return

        audio = self.asr_audio.copy()
        self.reset_audio_states()
        if audio:
            asyncio.run_coroutine_threadsafe(
                self.asr.handle_voice_stop(self, audio), self.loop
            )

    async def _process_mqtt_audio_message(self, message):
        """
        Process audio messages from the MQTT gateway: parse the 16-byte header, extract audio data, and apply AEC before enqueueing.

        Args:
            message: Audio message including the header

        Returns:
            bool: Whether the message was processed successfully
        """
        try:
            # Parse the timestamp.
            timestamp = int.from_bytes(message[8:12], "big")

            audio_data = message[16:]
            if self.audio_format == "pcm":
                # Raw PCM uplink: enqueue after AEC and validation.
                if len(audio_data) % 2:
                    audio_data = audio_data[:-1]
                if timestamp > 0 and self.client_aec:
                    audio_data = self._apply_aec(timestamp, audio_data)
                self._enqueue_pcm_uplink(audio_data)
                return True
            pcm_frame = self._decode_opus_packet(audio_data)
            if not pcm_frame:
                return True

            # Apply AEC if timestamp > 0 and AEC is enabled.
            if timestamp > 0 and self.client_aec:
                pcm_frame = self._apply_aec(timestamp, pcm_frame)

            self._enqueue_audio_frame(pcm_frame)
            return True
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Failed to parse WebSocket audio packet: {e}")

        # Processing failed; return False to indicate that processing should continue.
        return False

    def _apply_aec(self, timestamp: int, pcm_frame: bytes) -> bytes:
        """Apply AEC using a combined algorithm: cross-correlation delay estimation, Wiener filtering, and spectral subtraction."""
        try:
            if not pcm_frame or len(pcm_frame) == 0:
                return pcm_frame

            if not hasattr(self, "aec_audio_cache") or not self.aec_audio_cache:
                return pcm_frame

            mic_audio = np.frombuffer(pcm_frame, dtype=np.int16).astype(np.float32)
            mic_rms = np.sqrt(np.mean(mic_audio ** 2))

            if mic_rms < 100:
                return pcm_frame

            sorted_timestamps = sorted(self.aec_audio_cache.keys())
            if len(sorted_timestamps) < 2:
                return pcm_frame

            #========== Match reference frames (log-power spectrum matching) ==========
            n = len(mic_audio)

            # Find the closest timestamp as the starting point.
            closest_idx = min(range(len(sorted_timestamps)), key=lambda i: abs(sorted_timestamps[i] - timestamp))

            # Precompute the log-power spectrum of mic_audio for reuse in the loop, avoiding repeated FFTs.
            mic_window = np.hanning(n)
            mic_fft = np.fft.rfft(mic_audio * mic_window)
            mic_psd = np.abs(mic_fft) ** 2
            mic_log_psd = 10 * np.log10(mic_psd + 1e-8)
            mic_P_xx = np.dot(mic_log_psd, mic_log_psd)

            # Use log-power spectrum matching to find the best frame; search two frames before and after.
            best_corr = -1
            best_ref_idx = closest_idx
            best_ref_rms = 0.0

            for offset in range(-2, 3):  #T-2, T-1, T, T+1, T+2
                test_idx = closest_idx + offset
                if test_idx < 0 or test_idx >= len(sorted_timestamps):
                    continue
                test_ts = sorted_timestamps[test_idx]
                test_ref = np.frombuffer(self.aec_audio_cache[test_ts], dtype=np.int16).astype(np.float32)
                test_ref_rms = np.sqrt(np.mean(test_ref ** 2))
                if test_ref_rms < 50:
                    continue

                # Log-power spectrum correlation.
                test_window = np.hanning(len(test_ref))
                test_fft = np.fft.rfft(test_ref * test_window)
                test_psd = np.abs(test_fft) ** 2
                test_log_psd = 10 * np.log10(test_psd + 1e-8)
                P_xy = np.dot(mic_log_psd, test_log_psd)
                P_yy = np.dot(test_log_psd, test_log_psd)
                corr = abs(P_xy) / (np.sqrt(mic_P_xx) * np.sqrt(P_yy) + 1e-8)

                if corr > best_corr:
                    best_corr = corr
                    best_ref_idx = test_idx
                    best_ref_rms = test_ref_rms

            best_ts = sorted_timestamps[best_ref_idx]
            best_ref = np.frombuffer(self.aec_audio_cache[best_ts], dtype=np.int16).astype(np.float32)
            ref_rms = best_ref_rms

            if ref_rms < 50:
                return pcm_frame

            # Align the reference signal by extracting the same length.
            aligned_ref = best_ref[:n]
            if len(aligned_ref) < n:
                aligned_ref = np.pad(aligned_ref, (0, n - len(aligned_ref)))

            #========== Frequency-domain AEC processing (spectral subtraction) ==========
            # Acoustic-path phase distortion reduces time-domain correlation and makes P_xy sign-indefinite.
            # The frequency-domain magnitude spectrum is phase-independent; log-power spectrum correlation remains stable above 0.97.
            # Formula: result_mag = max(|mic_fft| - |ref_fft| * scale * coef, 0)

            mic_mag = np.abs(mic_fft)
            mic_phase = np.angle(mic_fft)
            ref_fft = np.fft.rfft(aligned_ref * np.hanning(n))
            ref_mag = np.abs(ref_fft)

            # Calculate the echo ratio (scale) in the frequency domain.
            scale = np.sum(mic_mag * ref_mag) / (np.dot(ref_mag, ref_mag) + 1e-8)

            # Adaptive coefficient: adjust dynamically based on scale and coh.
            # Higher scale (stronger echo) -> higher coef; higher coh (better match) -> higher coef.
            raw_coef = 1.0 + scale * 3 + (best_corr - 0.97) * 30
            coef = max(0.5, min(3.0, raw_coef))

            # Spectral subtraction (over-subtraction and half-wave rectification).
            echo_mag = ref_mag * scale * coef
            result_mag = np.maximum(mic_mag - echo_mag * 1.5, mic_mag * 0.1)

            # Preserve phase when reconstructing the signal.
            result_fft = result_mag * np.exp(1j * mic_phase)
            output = np.fft.irfft(result_fft, n)

            # If high confidence indicates pure echo, suppress it further to ensure VAD does not detect it.
            if best_corr >= 0.97 and ref_rms > 500:
                output = output * 0.3

            # Post-processing: clipping.
            output = np.clip(output, -32768, 32767)

            # Convert to bytes.
            result = output.astype(np.int16).tobytes()

            return result

        except Exception as e:
            self.logger.bind(tag=TAG).warning(f"[AEC] Processing failed: {e}")
            return pcm_frame

    def _decode_opus_packet(self, opus_packet: bytes) -> bytes:
        """
        Decode an Opus packet to PCM data.

        Args:
            opus_packet: Opus-encoded audio data

        Returns:
            bytes: Decoded PCM data, or None on failure
        """
        try:
            if not opus_packet or len(opus_packet) == 0:
                return None

            self._init_connection_state(self)
            pcm_frame = self._connection_opus_decoder.decode(opus_packet, 960)
            return pcm_frame
        except Exception as e:
            self.logger.bind(tag=TAG).debug(f"Opus decoding failed: {e}")
            return None

    def _init_connection_state(self, conn):
        """Initialize a dedicated Opus decoder for the connection."""
        if not hasattr(conn, "_connection_opus_decoder"):
            conn._connection_opus_decoder = opuslib_next.Decoder(16000, 1)

    async def handle_restart(self, message):
        """Handle a server restart request."""
        try:

            self.logger.bind(tag=TAG).info("Received server restart command; preparing to execute...")

            # Send the acknowledgment response.
            await self.websocket.send(
                json.dumps(
                    {
                        "type": "server",
                        "status": "success",
                        "message": "Server restarting...",
                        "content": {"action": "restart"},
                    }
                )
            )

            # Run the restart operation asynchronously.
            def restart_server():
                """Perform the actual restart."""
                time.sleep(1)
                self.logger.bind(tag=TAG).info("Restarting the server...")
                subprocess.Popen(
                    [sys.executable, "app.py"],
                    stdin=sys.stdin,
                    stdout=sys.stdout,
                    stderr=sys.stderr,
                    start_new_session=True,
                )
                os._exit(0)

            # Run the restart in a thread to avoid blocking the event loop.
            threading.Thread(target=restart_server, daemon=True).start()

        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Restart failed: {str(e)}")
            await self.websocket.send(
                json.dumps(
                    {
                        "type": "server",
                        "status": "error",
                        "message": f"Restart failed: {str(e)}",
                        "content": {"action": "restart"},
                    }
                )
            )

    def _initialize_components(self):
        try:
            if self.tts is None:
                self.tts = self._initialize_tts()
            # Open the TTS channel.
            asyncio.run_coroutine_threadsafe(
                self.tts.open_audio_channels(self), self.loop
            )
            if self.need_bind:
                self.bind_completed_event.set()
                return
            self.selected_module_str = build_module_string(
                self.config.get("selected_module", {})
            )
            self.logger = create_connection_logger(self.selected_module_str)

            """Initialize components."""
            if self.config.get("prompt") is not None:
                user_prompt = self.config["prompt"]
                # Initialize using a quick prompt.
                prompt = self.prompt_manager.get_quick_prompt(user_prompt)
                self.change_system_prompt(prompt)
                self.logger.bind(tag=TAG).info(
                    f"Quick component initialization: prompt succeeded {prompt[:50]}..."
                )

            """Initialize local components."""
            if self.vad is None:
                self.vad = self._vad
            if self.asr is None:
                try:
                    self.asr = self._initialize_asr()
                except Exception as e:
                    # Treat configuration errors as unavailable as well.
                    self.logger.bind(tag=TAG).error(f"ASR initialization error: {e}")
            if self.asr is None:
                self._asr_load_failed = True
                self.logger.bind(tag=TAG).error(
                    "ASR is not ready; speech recognition is unavailable for this connection."
                )
                asyncio.run_coroutine_threadsafe(
                    self._notice_asr_unavailable(), self.loop
                )
            else:
                self._initialize_voiceprint()
                # Start the consumer thread before releasing the buffer.
                asyncio.run_coroutine_threadsafe(
                    self.asr.open_audio_channels(self), self.loop
                )
                self._mark_asr_ready()

            """Load memory."""
            self._initialize_memory()
            """Load intent recognition."""
            self._initialize_intent()
            """Initialize the reporting thread."""
            self._init_report_threads()
            """Update the system prompt."""
            self._init_prompt_enhancement()
            """Injecting Tool Callfew-shotExample:function_callMode)"""
            self._inject_tool_call_fewshot()

        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Example component failed: {e}")

    async def _notice_asr_unavailable(self):
        """Text only, not tts start/stop: firmware Return Idle It's clear."""
        try:
            await send_tts_message(self, "sentence_start", ASR_UNAVAILABLE_NOTICE)
        except Exception as e:
            self.logger.bind(tag=TAG).warning(f"Release ASR No hint to fail: {e}")

    def _init_prompt_enhancement(self):

        # Update Context Information
        self.prompt_manager.update_context_info(self, self.client_ip)
        enhanced_prompt = self.prompt_manager.build_enhanced_prompt(
            self.config["prompt"],
            self.device_id,
            self.client_ip,
            emoji_enabled=(self.features or {}).get("emoji", True),
        )
        if enhanced_prompt:
            self.change_system_prompt(enhanced_prompt)
            self.logger.bind(tag=TAG).debug("System Hint enhanced")

    def _inject_tool_call_fewshot(self):
        """Injecting Tool Call few-shot Example to dialogue history.
        Structure: Positive sample (example tool call) in dynamic system Before that, pre-hit prefix cache;
        Negative sample (go to example) in dynamic system This post is part of our special coverage Syria Protests 2011.
        Make sure the model last sees before it handles user messages."No tools"Behavior mode.
        """
        if self.intent_type != "function_call":
            return
        if not hasattr(self, "func_handler") or self.func_handler is None:
            return

        tools = self.func_handler.get_functions()
        if not tools:
            return

        tool_names = {t.get("function", {}).get("name") for t in tools}

        #=== few-shot Exampleis_temporary）===
        # Presentation direct_answer Carry response Use of parameters, one call to complete response

        # Example:1: direct_answer（Reply in response Parameters, No Recursive)
        da_tc_id = "fewshot_da_001"
        self.dialogue.put(Message(role="user", content="Tell me a story.", is_temporary=True))
        self.dialogue.put(Message(
            role="assistant",
            tool_calls=[{
                "id": da_tc_id,
                "function": {"arguments": '{"response": "Okay, what kind do you want to hear? Storybooks, adventures, jokes? I will talk to you.~"}', "name": "direct_answer"},
                "type": "function", "index": 0,
            }],
            is_temporary=True,
        ))
        self.dialogue.put(Message(
            role="tool", tool_call_id=da_tc_id,
            content="Direct reply received", is_temporary=True,
        ))

        # Example:2: Real Tool Call()handle_exit_intent）
        if "handle_exit_intent" in tool_names:
            tc_id = "fewshot_exit_001"
            self.dialogue.put(Message(role="user", content="Bye.", is_temporary=True))
            self.dialogue.put(Message(
                role="assistant",
                tool_calls=[{
                    "id": tc_id,
                    "function": {"arguments": '{"say_goodbye": "See you later.~"}', "name": "handle_exit_intent"},
                    "type": "function", "index": 0,
                }],
                is_temporary=True,
            ))
            self.dialogue.put(Message(
                role="tool", tool_call_id=tc_id,
                content="Withdrawal intention processed", is_temporary=True,
            ))
            self.dialogue.put(Message(
                role="assistant", content="See you later.~", is_temporary=True,
            ))

        self.logger.bind(tag=TAG).debug("Injected Tool Call few-shot Example:")

    def _init_report_threads(self):
        """InitializeASRandTTSReport to line"""
        if not self.read_config_from_api or self.need_bind:
            return
        if self.chat_history_conf == 0:
            return
        if self.report_thread is None or not self.report_thread.is_alive():
            self.report_thread = threading.Thread(
                target=self._report_worker, daemon=True
            )
            self.report_thread.start()
            self.logger.bind(tag=TAG).info("TTSReporting process started.")

    def _initialize_tts(self):
        """InitializeTTS"""
        tts = None
        if not self.need_bind:
            tts = initialize_tts(self.config)

        if tts is None:
            tts = DefaultTTS(self.config, delete_audio_file=True)

        return tts

    def _initialize_asr(self):
        """InitializeASR"""
        if (
                self._asr is not None
                and hasattr(self._asr, "interface_type")
                and self._asr.interface_type == InterfaceType.LOCAL
        ):
            # If it's publicASRIt's a local service and it's a direct return.
            # Because of a local example.ASR, Could be shared by multiple connections
            asr = self._asr
        else:
            # If it's publicASRIt's a remote service. Initialize a new example.
            # Because it's remote.ASR, InvolvingwebsocketConnect and receive threads, each of which requires an example
            asr = initialize_asr(self.config)

        return asr

    def _initialize_voiceprint(self):
        """Initialise acoustic recognition for current connection"""
        try:
            voiceprint_config = self.config.get("voiceprint", {})
            if voiceprint_config:
                voiceprint_provider = VoiceprintProvider(voiceprint_config)
                if voiceprint_provider is not None and voiceprint_provider.enabled:
                    self.voiceprint_provider = voiceprint_provider
                    self.logger.bind(tag=TAG).info("Soundprint recognition is dynamic when connected")
                else:
                    self.logger.bind(tag=TAG).debug("Soundprint recognition enabled but not fully configured")
            else:
                self.logger.bind(tag=TAG).info("Soundprint recognition not enabled")
        except Exception as e:
            self.logger.bind(tag=TAG).warning(f"Initialisation of voiceprint recognition failed: {str(e)}")

    async def _background_initialize(self):
        """Initialize configurations and components in the backstage (without blocking the main cycle at all)"""
        try:
            # Step to Differentiate Configuration
            await self._initialize_private_config_async()
            # Initializing component in an online pool
            self.executor.submit(self._initialize_components)
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Backstage initialization failed: {e}")

    async def _initialize_private_config_async(self):
        """Get differential configurations from interface step-by-step (a step-by-step version without blocking the main cycle)"""
        if not self.read_config_from_api:
            self.need_bind = False
            self.bind_completed_event.set()
            return
        try:
            begin_time = time.time()
            private_config = await get_private_config_from_api(
                self.config,
                self.headers.get("device-id"),
                self.headers.get("client-id", self.headers.get("device-id")),
            )
            private_config["delete_audio"] = bool(self.config.get("delete_audio", True))
            private_config["tts_timeout"] = self.config.get("tts_timeout", 15)
            self.logger.bind(tag=TAG).info(
                f"{time.time() - begin_time} sec, Step to Differential Configuration Successful: {json.dumps(filter_sensitive_info(private_config), ensure_ascii=False)}"
            )
            self.need_bind = False
            self.bind_completed_event.set()
        except DeviceNotFoundException as e:
            self.need_bind = True
            private_config = {}
        except DeviceBindException as e:
            self.need_bind = True
            self.bind_code = e.bind_code
            private_config = {}
        except Exception as e:
            self.need_bind = True
            self.logger.bind(tag=TAG).error(f"Step to differential configuration failed: {e}")
            private_config = {}

        init_llm, init_tts, init_memory, init_intent = (
            False,
            False,
            False,
            False,
        )

        init_vad = check_vad_update(self.common_config, private_config)
        init_asr = check_asr_update(self.common_config, private_config)

        if init_vad:
            self.config["VAD"] = private_config["VAD"]
            self.config["selected_module"]["VAD"] = private_config["selected_module"][
                "VAD"
            ]
        if init_asr:
            self.config["ASR"] = private_config["ASR"]
            self.config["selected_module"]["ASR"] = private_config["selected_module"][
                "ASR"
            ]
        if private_config.get("TTS", None) is not None:
            init_tts = True
            self.config["TTS"] = private_config["TTS"]
            self.config["selected_module"]["TTS"] = private_config["selected_module"][
                "TTS"
            ]
        if private_config.get("LLM", None) is not None:
            init_llm = True
            self.config["LLM"] = private_config["LLM"]
            self.config["selected_module"]["LLM"] = private_config["selected_module"][
                "LLM"
            ]
        if private_config.get("VLLM", None) is not None:
            self.config["VLLM"] = private_config["VLLM"]
            self.config["selected_module"]["VLLM"] = private_config["selected_module"][
                "VLLM"
            ]
        if private_config.get("Memory", None) is not None:
            init_memory = True
            self.config["Memory"] = private_config["Memory"]
            self.config["selected_module"]["Memory"] = private_config[
                "selected_module"
            ]["Memory"]
        if private_config.get("Intent", None) is not None:
            init_intent = True
            self.config["Intent"] = private_config["Intent"]
            model_intent = private_config.get("selected_module", {}).get("Intent", {})
            self.config["selected_module"]["Intent"] = model_intent
            # Load Plugin Configuration
            if model_intent != "Intent_nointent":
                plugin_from_server = private_config.get("plugins", {})
                for plugin, config_str in plugin_from_server.items():
                    plugin_from_server[plugin] = json.loads(config_str)
                # Copy the module level plugin configuration to the specific function name,
                # Facilitating follow-up per-function Find description,news_sources Organisation
                for module_name, func_names in module_func_map.items():
                    if module_name in plugin_from_server:
                        module_config = plugin_from_server[module_name]
                        for func_name in func_names:
                            if func_name not in plugin_from_server:
                                plugin_from_server[func_name] = module_config
                self.config["plugins"] = plugin_from_server
                # Expand the module level plugin name to a function First Name
                expanded_functions = []
                for plugin_key in plugin_from_server.keys():
                    if plugin_key in all_function_registry:
                        expanded_functions.append(plugin_key)
                    elif plugin_key in module_func_map:
                        expanded_functions.extend(module_func_map[plugin_key])
                    else:
                        expanded_functions.append(plugin_key)
                self.config["Intent"][self.config["selected_module"]["Intent"]][
                    "functions"
                ] = expanded_functions
        if private_config.get("prompt", None) is not None:
            self.config["prompt"] = private_config["prompt"]
        # Fetch Soundprint Information
        if private_config.get("voiceprint", None) is not None:
            self.config["voiceprint"] = private_config["voiceprint"]
        if private_config.get("summaryMemory", None) is not None:
            self.config["summaryMemory"] = private_config["summaryMemory"]
        if private_config.get("device_max_output_size", None) is not None:
            self.max_output_size = int(private_config["device_max_output_size"])
        if private_config.get("chat_history_conf", None) is not None:
            self.chat_history_conf = int(private_config["chat_history_conf"])
        # The old management ' s successful response to missing fields indicates no increase in the limit; the read failure is not known as an empty strategy.
        self.config["mcp_server_disabled_tools"] = (
            None if self.need_bind else private_config.get("mcp_server_disabled_tools", {})
        )
        if private_config.get("mcp_endpoint", None) is not None:
            self.config["mcp_endpoint"] = private_config["mcp_endpoint"]
        if private_config.get("mcp_endpoint_disabled_tools", None) is not None:
            self.config["mcp_endpoint_disabled_tools"] = private_config[
                "mcp_endpoint_disabled_tools"
            ]
        if private_config.get("mcp_forward_speaker", None) is not None:
            self.config["mcp_forward_speaker"] = private_config["mcp_forward_speaker"]
        if private_config.get("context_providers", None) is not None:
            self.config["context_providers"] = private_config["context_providers"]

        # Injecting replacement words to TTS Module Configuration
        if private_config.get("correct_words", None) is not None:
            select_tts_module = self.config["selected_module"]["TTS"]
            self.config["TTS"][select_tts_module]["correct_words"] = private_config[
                "correct_words"
            ]

        # Connect their own pool; default pool reserved to_thread The reasoning.
        if self.executor is None:  #close() Released
            return
        try:
            modules = await self.loop.run_in_executor(
                self.executor,
                initialize_modules,
                self.logger,
                private_config,
                init_vad,
                init_asr,
                init_llm,
                init_tts,
                init_memory,
                init_intent,
            )
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Initializing component failed: {e}")
            modules = {}
        if modules.get("tts", None) is not None:
            self.tts = modules["tts"]
        if modules.get("vad", None) is not None:
            self.vad = modules["vad"]
        if modules.get("asr", None) is not None:
            self.asr = modules["asr"]
        if modules.get("llm", None) is not None:
            self.llm = modules["llm"]
        if modules.get("intent", None) is not None:
            self.intent = modules["intent"]
        if modules.get("memory", None) is not None:
            self.memory = modules["memory"]

    def _initialize_memory(self):
        if self.memory is None:
            return
        """Initialization memory module"""
        self.memory.init_memory(
            role_id=self.device_id,
            llm=self.llm,
            summary_memory=self.config.get("summaryMemory", None),
            save_to_file=not self.read_config_from_api,
        )

        # Fetch Memory Summary Configuration
        memory_config = self.config["Memory"]
        memory_type = self.config["Memory"][self.config["selected_module"]["Memory"]][
            "type"
        ]
        # If used nomen or mem_report_only, Direct Return
        if memory_type == "nomem" or memory_type == "mem_report_only":
            return
        # Use mem_local_short Mode
        elif memory_type == "mem_local_short":
            memory_llm_name = memory_config[self.config["selected_module"]["Memory"]][
                "llm"
            ]
            if memory_llm_name and memory_llm_name in self.config["LLM"]:
                # If you have a special purposeLLM, Create independentLLMExamples
                from core.utils import llm as llm_utils

                memory_llm_config = self.config["LLM"][memory_llm_name]
                memory_llm_type = memory_llm_config.get("type", memory_llm_name)
                memory_llm = llm_utils.create_instance(
                    memory_llm_type, memory_llm_config
                )
                self.logger.bind(tag=TAG).info(
                    f"Created a special for memory summary.LLM: {memory_llm_name}, Type: {memory_llm_type}"
                )
                self.memory.set_llm(memory_llm)
            else:
                # Use master otherwiseLLM
                self.memory.set_llm(self.llm)
                self.logger.bind(tag=TAG).info("UserLLMAs an intent recognition model.")

    def _initialize_intent(self):
        if self.intent is None:
            return
        self.intent_type = self.config["Intent"][
            self.config["selected_module"]["Intent"]
        ]["type"]
        if self.intent_type == "function_call" or self.intent_type == "intent_llm":
            self.load_function_plugin = True
        """Initialization intent recognition module"""
        # Get Intent Identification Configuration
        intent_config = self.config["Intent"]
        intent_type = self.config["Intent"][self.config["selected_module"]["Intent"]][
            "type"
        ]

        # If used nointent, Direct Return
        if intent_type == "nointent":
            return
        # Use intent_llm Mode
        elif intent_type == "intent_llm":
            intent_llm_name = intent_config[self.config["selected_module"]["Intent"]][
                "llm"
            ]

            if intent_llm_name and intent_llm_name in self.config["LLM"]:
                # If you have a special purposeLLM, Create independentLLMExamples
                from core.utils import llm as llm_utils

                intent_llm_config = self.config["LLM"][intent_llm_name]
                intent_llm_type = intent_llm_config.get("type", intent_llm_name)
                intent_llm = llm_utils.create_instance(
                    intent_llm_type, intent_llm_config
                )
                self.logger.bind(tag=TAG).info(
                    f"Created a special purpose for intent recognition.LLM: {intent_llm_name}, Type: {intent_llm_type}"
                )
                self.intent.set_llm(intent_llm)
            else:
                # Use master otherwiseLLM
                self.intent.set_llm(self.llm)
                self.logger.bind(tag=TAG).info("UserLLMAs an intent recognition model.")

        """Load Unified Tool Processor"""
        self.func_handler = UnifiedToolHandler(self)

        # Step Initialisation Tool Processor
        if hasattr(self, "loop") and self.loop:
            asyncio.run_coroutine_threadsafe(self.func_handler._initialize(), self.loop)

    def change_system_prompt(self, prompt):
        self.prompt = prompt
        # Update SystempromptTo Context
        self.dialogue.update_system_message(self.prompt)

    def _turn_cancelled(self, current_sentence_id):
        """The rotations corresponding to this mandate have been cancelled or replaced by new rounds."""
        return self.client_abort or current_sentence_id != self.sentence_id

    def chat(self, query, depth=0, speaker=None, current_sentence_id=None):
        # speaker: This wheel-printed I.D. snapshot, call down with the tool; only top-level callsdepth=0）
        # is a rotating owner (generated and registered) sentence_id）, Recursive tasks must follow the original load
        if current_sentence_id is None:
            if depth == 0:
                current_sentence_id = uuid.uuid4().hex
                self.sentence_id = current_sentence_id
            else:
                self.logger.bind(tag=TAG).error(
                    f"Recursive chat Missing current_sentence_id, depth={depth}, Denied execution"
                )
                return None

        if self._turn_cancelled(current_sentence_id):
            return True

        if query is not None:
            self.logger.bind(tag=TAG).info(f"Large model received user message: {query}")

        # New Session for Top LevelIDAnd sendFIRSTRequest
        if depth == 0:
            self.dialogue.put(Message(role="user", content=query))
            self.tts.tts_text_queue.put(
                TTSMessageDTO(
                    sentence_id=current_sentence_id,
                    sentence_type=SentenceType.FIRST,
                    content_type=ContentType.ACTION,
                )
            )

        # Sets maximum regression depth to avoid infinite loops, adjusted to actual needs
        MAX_DEPTH = 5
        force_final_answer = False  #Whether the tag enforces the final answer

        if depth >= MAX_DEPTH:
            self.logger.bind(tag=TAG).debug(
                f"Maximum tool call depth reached {MAX_DEPTH}, Answers will be mandatory based on available information"
            )
            force_final_answer = True
            # Add System Command, Request LLM Reply based on available information
            self.dialogue.put(
                Message(
                    role="user",
                    content="[System Hint] The maximum number of times a tool can be called has been reached, and please provide the final answer directly, based on all the information that is currently available. Do not try to call any more tools.",
                )
            )

        # Define intent functions
        functions = None
        # Disable tool call when maximum depth reached, force LLM Just answer.
        if (
                self.intent_type == "function_call"
                and hasattr(self, "func_handler")
                and not force_final_answer
        ):
            functions = list(self.func_handler.get_functions())
            # Injection only on first level call direct_answer Virtual Tools
            # Recursive Call(s)depth>0）Do not injection, and avoid retweeting the model when generating text responses direct_answer Leads to a cycle
            if functions is not None and depth == 0:
                functions.append(DIRECT_ANSWER_TOOL)

        response_message = []

        try:
            # Use memory dialogue
            memory_str = None
            # Only whenqueryNon-empty (inquiries on behalf of users)
            if self.memory is not None and query:
                future = asyncio.run_coroutine_threadsafe(
                    self.memory.query_memory(query), self.loop
                )
                memory_str = future.result()

            if self._turn_cancelled(current_sentence_id):
                return True

            # Only when the speaker first appeared. system, This is the first round in the history of dialogue.
            # Avoid each round system Repeating name-inducing models
            speaker_for_system = None
            # Show name only for current round of data → query JSON）, Do not read and send overwritten connections
            cs = ""
            if speaker is not None:
                cs = (speaker.name or "").strip()
            if not cs and depth == 0 and query:
                q = query.strip()
                if q.startswith("{") and q.endswith("}"):
                    try:
                        parsed = json.loads(q)
                        if isinstance(parsed, dict):
                            cs = str(parsed.get("speaker") or "").strip()
                    except (json.JSONDecodeError, TypeError, ValueError):
                        pass
            if cs and cs != UNKNOWN_SPEAKER_NAME and cs not in self.system_introduced_speakers:
                self.system_introduced_speakers.add(cs)
                speaker_for_system = cs

            cancel_kwargs = (
                {"cancel_check": lambda: self._turn_cancelled(current_sentence_id)}
                if getattr(self.llm, "supports_cancel_check", False) else {}
            )
            if self.intent_type == "function_call" and functions is not None:
                # Use supportfunctionsYes.streamingInterface
                llm_responses = self.llm.response_with_functions(
                    self.session_id,
                    self.dialogue.get_llm_dialogue_with_memory(
                        memory_str, self.config.get("voiceprint", {}), speaker_for_system
                    ),
                    functions=functions,
                    **cancel_kwargs,
                )
            else:
                llm_responses = self.llm.response(
                    self.session_id,
                    self.dialogue.get_llm_dialogue_with_memory(
                        memory_str, self.config.get("voiceprint", {}), speaker_for_system
                    ),
                    **cancel_kwargs,
                )
        except Exception as e:
            if self._turn_cancelled(current_sentence_id):
                return True
            self.logger.bind(tag=TAG).error(f"LLM Process error {query}: {e}")
            return None

        # Process flow response
        tool_call_flag = False
        # Support multiple parallel tools to call - Use list storage
        tool_calls_list = []  #Format: [{"id": "", "name": "", "arguments": ""}]
        content_arguments = ""
        emotion_flag = True
        try:
            for response in llm_responses:
                if self._turn_cancelled(current_sentence_id):
                    break
                if self.intent_type == "function_call" and functions is not None:
                    content, tools_call = response
                    if "content" in response:
                        content = response["content"]
                        tools_call = None
                    if content is not None and len(content) > 0:
                        content_arguments += content

                    if not tool_call_flag and content_arguments.startswith("<tool_call>"):
                        # print("content_arguments", content_arguments)
                        tool_call_flag = True

                    if tools_call is not None and len(tools_call) > 0:
                        tool_call_flag = True
                        self._merge_tool_calls(tool_calls_list, tools_call)

                    # Fluid Ripping direct_answer Yes. response Parameters, real time delivery TTS
                    # Security buffer zone used to prevent JSON Closed sign leaked to TTS
                    _DA_STREAM_BUFFER = 5
                    for tc in tool_calls_list:
                        if tc["name"] == "direct_answer" and tc.get("arguments"):
                            da_text = self._extract_direct_answer_response(tc["arguments"])
                            sent_len = tc.get("_da_sent", 0)
                            if da_text and len(da_text) > sent_len:
                                safe_end = max(sent_len, len(da_text) - _DA_STREAM_BUFFER)
                                if safe_end > sent_len:
                                    new_part = da_text[sent_len:safe_end]
                                    # Clear delta Could be leaking. JSON Close the trash.
                                    new_part = self._clean_response_garbage(new_part)
                                    if new_part:
                                        tc["_da_sent"] = safe_end
                                        self.tts.tts_text_queue.put(
                                            TTSMessageDTO(
                                                sentence_id=current_sentence_id,
                                                sentence_type=SentenceType.MIDDLE,
                                                content_type=ContentType.TEXT,
                                                content_detail=new_part,
                                            )
                                        )
                else:
                    content = response

                # Yes.llmRetrieving emotional expression in responses, one round of dialogue only at the beginning
                if emotion_flag and content is not None and content.strip():
                    if (self.features or {}).get("emoji", True):
                        asyncio.run_coroutine_threadsafe(
                            textUtils.get_emotion(self, content),
                            self.loop,
                        )
                    emotion_flag = False

                if content is not None and len(content) > 0:
                    if not tool_call_flag:
                        response_message.append(content)
                        self.tts.tts_text_queue.put(
                            TTSMessageDTO(
                                sentence_id=current_sentence_id,
                                sentence_type=SentenceType.MIDDLE,
                                content_type=ContentType.TEXT,
                                content_detail=content,
                            )
                        )
        except Exception as e:
            if self._turn_cancelled(current_sentence_id):
                return True
            self.logger.bind(tag=TAG).error(f"LLM stream processing error: {e}")
            self.tts.tts_text_queue.put(
                TTSMessageDTO(
                    sentence_id=current_sentence_id,
                    sentence_type=SentenceType.MIDDLE,
                    content_type=ContentType.TEXT,
                    content_detail=get_system_error_response(self.config),
                )
            )
            if depth == 0:
                self.tts.tts_text_queue.put(
                    TTSMessageDTO(
                        sentence_id=current_sentence_id,
                        sentence_type=SentenceType.LAST,
                        content_type=ContentType.ACTION,
                    )
                )
            return
        finally:
            close_stream = getattr(llm_responses, "close", None)
            if close_stream is not None:
                try:
                    close_stream()
                except Exception as e:
                    self.logger.bind(tag=TAG).debug(f"Failed to close the LLM stream: {e}")
            self.logger.bind(tag=TAG).debug(
                f"CHAT_STREAM_END turn={current_sentence_id} interrupted={self._turn_cancelled(current_sentence_id)}"
            )

        # A new round expires: no tool is executed, no history is written; only when interrupted skips the tool.partial Still Write
        if current_sentence_id != self.sentence_id:
            return True

        # Processfunction call
        if tool_call_flag and not self.client_abort:
            bHasError = False
            # Process text-based tool call formats
            if len(tool_calls_list) == 0 and content_arguments:
                a = extract_json_from_string(content_arguments)
                if a is not None:
                    try:
                        content_arguments_json = json.loads(a)
                        tool_calls_list.append(
                            {
                                "id": str(uuid.uuid4().hex),
                                "name": content_arguments_json["name"],
                                "arguments": json.dumps(
                                    content_arguments_json["arguments"],
                                    ensure_ascii=False,
                                ),
                            }
                        )
                    except Exception as e:
                        bHasError = True
                        response_message.append(a)
                else:
                    bHasError = True
                    response_message.append(content_arguments)
                if bHasError:
                    self.logger.bind(tag=TAG).error(
                        f"function call error: {content_arguments}"
                    )

            if not bHasError and len(tool_calls_list) > 0:
                # Process direct_answer Virtual Tools
                direct_answer_calls = [tc for tc in tool_calls_list if tc["name"] == "direct_answer"]
                real_tool_calls = [tc for tc in tool_calls_list if tc["name"] != "direct_answer"]

                if direct_answer_calls:
                    self.logger.bind(tag=TAG).debug(
                        f"Model selection direct_answer, Fluid reported., Writing Dialogue History"
                    )
                    for tc in direct_answer_calls:
                        da_response = self._extract_direct_answer_response(tc.get("arguments", "{}"))
                        if da_response:
                            # Refresh unspatted parts of the current buffer zone
                            sent_len = tc.get("_da_sent", 0)
                            remaining = da_response[sent_len:]
                            if remaining:
                                remaining = self._clean_response_garbage(remaining)
                                if remaining:
                                    self.tts.tts_text_queue.put(
                                        TTSMessageDTO(
                                            sentence_id=current_sentence_id,
                                            sentence_type=SentenceType.MIDDLE,
                                            content_type=ContentType.TEXT,
                                            content_detail=remaining,
                                        )
                                    )
                            # Writing Dialogue History
                            da_response = self._clean_response_garbage(da_response)
                            self.tts.store_tts_text(current_sentence_id, da_response)
                            self.dialogue.put(Message(role="assistant", content=da_response))

                    if not real_tool_calls:
                        if depth == 0:
                            self.tts.tts_text_queue.put(
                                TTSMessageDTO(
                                    sentence_id=current_sentence_id,
                                    sentence_type=SentenceType.LAST,
                                    content_type=ContentType.ACTION,
                                )
                            )
                        return

                    tool_calls_list = real_tool_calls

            if not bHasError and len(tool_calls_list) > 0:
                self.logger.bind(tag=TAG).debug(
                    f"Detected {len(tool_calls_list)} Tool Call"
                )

                # LLM Texts already broadcast during the flow phase
                streamed_text = ""
                if len(response_message) > 0:
                    streamed_text = "".join(response_message)
                    self.tts.store_tts_text(current_sentence_id, streamed_text)
                    self.dialogue.put(Message(role="assistant", content=streamed_text))
                response_message.clear()

                # Collect all tools to call Future
                futures_with_data = []

                def cancel_pending_tools():
                    for f, _, _ in futures_with_data:
                        f.cancel()

                for tool_call_data in tool_calls_list:
                    if self._turn_cancelled(current_sentence_id):
                        # Submitted future Cancel Together
                        cancel_pending_tools()
                        return True
                    self.logger.bind(tag=TAG).debug(
                        f"function_name={tool_call_data['name']}, function_id={tool_call_data['id']}, function_arguments={tool_call_data['arguments']}"
                    )

                    # Use public reporting tool to call
                    tool_input = json.loads(tool_call_data.get("arguments") or "{}")
                    enqueue_tool_report(self, tool_call_data['name'], tool_input)

                    async def invoke_tool(data=tool_call_data):
                        # Once submitted to the cycle of events, there may also be a change of wheel to judge again before it is actually implemented.
                        if self._turn_cancelled(current_sentence_id):
                            return None
                        return await self.func_handler.handle_llm_function_call(
                            self, data, speaker=speaker
                        )

                    future = asyncio.run_coroutine_threadsafe(invoke_tool(), self.loop)
                    futures_with_data.append((future, tool_call_data, tool_input))

                # Tool calls timeout, configuration, default30sec
                tool_call_timeout = int(self.config.get("tool_call_timeout", 30))
                # Waiting for the end of the negotiation process (actually the slowest waiting time)
                tool_results = []

                for future, tool_call_data, tool_input in futures_with_data:
                    try:
                        # Division: Wake up upon completion, response cancelled during waiting period, total budget tool_call_timeout
                        deadline = time.time() + tool_call_timeout
                        while True:
                            try:
                                result = future.result(timeout=0.2)
                                break
                            except concurrent.futures.TimeoutError:
                                if self._turn_cancelled(current_sentence_id):
                                    cancel_pending_tools()
                                    return True
                                if time.time() >= deadline:
                                    raise
                        if self._turn_cancelled(current_sentence_id):
                            # Cancel remaining unfinished future
                            cancel_pending_tools()
                            return True
                        if result is None:
                            # Plugin Function Return By itself None: It's not canceled.
                            self.logger.bind(tag=TAG).error(
                                f"Tools {tool_call_data['name']} Back None, By error"
                            )
                            result = ActionResponse(
                                action=Action.ERROR,
                                result="The tool has not returned. Please try again later!",
                            )
                        tool_results.append((result, tool_call_data))
                        # Use public method to report results
                        enqueue_tool_report(self, tool_call_data['name'], tool_input, str(result.result) if result.result else None, report_tool_call=False)

                    except Exception as e:
                        self.logger.bind(tag=TAG).error(
                            f"Tool call timeout or anomaly: {tool_call_data['name']}, Error: {e}"
                        )
                        # Returns the error response over time to avoid the whole flowcard Die.
                        tool_results.append((
                            ActionResponse(action=Action.ERROR, result="Oh, there's something wrong with the network. Please try again later!"),
                            tool_call_data
                        ))
                        # Reporting error caller
                        enqueue_tool_report(self, tool_call_data['name'], tool_input, str(e), report_tool_call=False)

                # Harmonized treatment tool call results
                if self._turn_cancelled(current_sentence_id):
                    return True
                if tool_results:
                    self._handle_function_result(
                        tool_results, depth=depth, streamed_text=streamed_text,
                        speaker=speaker, current_sentence_id=current_sentence_id,
                    )

        # Do not write after a change of wheel and still write when interrupted partial
        if current_sentence_id != self.sentence_id:
            return True
        if len(response_message) > 0:
            text_buff = "".join(response_message)
            self.tts.store_tts_text(current_sentence_id, text_buff)
            self.dialogue.put(Message(role="assistant", content=text_buff))

        # After the break. stop It's straight. There's no need to close it.
        if depth == 0 and not self.client_abort:
            self.tts.tts_text_queue.put(
                TTSMessageDTO(
                    sentence_id=current_sentence_id,
                    sentence_type=SentenceType.LAST,
                    content_type=ContentType.ACTION,
                )
            )
            # UselambdaDelayed calculation, onlyDEBUGOnly on levelget_llm_dialogue()
            self.logger.bind(tag=TAG).debug(
                lambda: json.dumps(
                    self.dialogue.get_llm_dialogue(), indent=4, ensure_ascii=False
                )
            )

        return True

    def _handle_function_result(self, tool_results, depth, streamed_text="", speaker=None, current_sentence_id=None):
        current_sentence_id = current_sentence_id or self.sentence_id

        if self._turn_cancelled(current_sentence_id):
            return
        need_llm_tools = []
        record_tools = []

        for result, tool_call_data in tool_results:
            if self._turn_cancelled(current_sentence_id):
                return
            if result.action in [
                Action.RESPONSE,
                Action.NOTFOUND,
                Action.ERROR,
            ]:
                text = result.response if result.response else result.result
                if streamed_text and text in streamed_text:
                    self.logger.bind(tag=TAG).debug(
                        f"Skipping duplicate TTS for tool {tool_call_data['name']}, already streamed"
                    )
                else:
                    self.tts.tts_one_sentence(self, ContentType.TEXT, content_detail=text, sentence_id=current_sentence_id)
                    self.tts.store_tts_text(current_sentence_id, text)
                self.dialogue.put(Message(role="assistant", content=text))
            elif result.action == Action.REQLLM:
                need_llm_tools.append((result, tool_call_data))
            elif result.action == Action.RECORD:
                record_tools.append((result, tool_call_data))
            else:
                pass

        # Action.RECORD: Write full tool call chain (assistant(tool_calls) → tool(result) → assistant(response)）
        if self._turn_cancelled(current_sentence_id):
            return
        # Model learned from history to tool call mode, no extra callLLM
        if record_tools:
            # Construct assistant Messages tool_calls）, Records"What tools did the model use?"
            all_tool_calls = [
                {
                    "id": tool_call_data["id"],
                    "function": {
                        "arguments": (
                            "{}"
                            if tool_call_data["arguments"] == ""
                            else tool_call_data["arguments"]
                        ),
                        "name": tool_call_data["name"],
                    },
                    "type": "function",
                    "index": idx,
                }
                for idx, (_, tool_call_data) in enumerate(record_tools)
            ]
            self.dialogue.put(Message(role="assistant", tool_calls=all_tool_calls))

            # Write the results of each tool, record them"What did the tool return?"
            for result, tool_call_data in record_tools:
                text = result.result or ""
                self.dialogue.put(
                    Message(
                        role="tool",
                        tool_call_id=(
                            str(uuid.uuid4())
                            if tool_call_data["id"] is None
                            else tool_call_data["id"]
                        ),
                        content=text,
                    )
                )

            # Use the fixed text as the final response, complete the standard three-part, and ensure that the next message is user Instead of answering. tool
            response_parts = []
            for result, _ in record_tools:
                resp = result.response or result.result
                if resp:
                    response_parts.append(resp)
            if response_parts:
                self.dialogue.put(Message(role="assistant", content="，".join(response_parts)))

        if need_llm_tools:
            all_tool_calls = [
                {
                    "id": tool_call_data["id"],
                    "function": {
                        "arguments": (
                            "{}"
                            if tool_call_data["arguments"] == ""
                            else tool_call_data["arguments"]
                        ),
                        "name": tool_call_data["name"],
                    },
                    "type": "function",
                    "index": idx,
                }
                for idx, (_, tool_call_data) in enumerate(need_llm_tools)
            ]
            self.dialogue.put(Message(role="assistant", tool_calls=all_tool_calls))

            for result, tool_call_data in need_llm_tools:
                text = result.result
                if text is not None and len(text) > 0:
                    self.dialogue.put(
                        Message(
                            role="tool",
                            tool_call_id=(
                                str(uuid.uuid4())
                                if tool_call_data["id"] is None
                                else tool_call_data["id"]
                            ),
                            content=text,
                        )
                    )

            self.chat(
                None, depth=depth + 1, speaker=speaker,
                current_sentence_id=current_sentence_id,
            )

    def _report_worker(self):
        """Chat log reporting work"""
        while not self.stop_event.is_set():
            try:
                # Get data from the queue and set timeout to check stop events regularly
                item = self.report_queue.get(timeout=1)
                if item is None:  #Testing drug-ball objects
                    self.report_queue.task_done()
                    break
                try:
                    # The slow request and re-trying of the chat line pool have been avoided within the dedicated reporting route.
                    if not self.stop_event.is_set():
                        self._process_report(*item)
                except Exception as e:
                    self.logger.bind(tag=TAG).error(f"Chat logs are reporting unusual.: {e}")
                finally:
                    self.report_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.bind(tag=TAG).error(f"Chat records reporting unusual work lines: {e}")

        self.logger.bind(tag=TAG).info("Chat log reporting quit")

    def _process_report(self, type, text, audio_data, report_time):
        """Dealing with reporting tasks"""
        try:
            # Execute walk-in reporting (run in event cycle)
            asyncio.run(report(self, type, text, audio_data, report_time))
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Reported handling irregularities: {e}")

    def clearSpeakStatus(self):
        self.client_is_speaking = False
        self.logger.bind(tag=TAG).debug(f"Clear Service Speech State")

    async def close(self, ws=None):
        """Resource clean-up methodology"""
        try:
            # Clear VAD Connect Resource
            if (
                    hasattr(self, "vad")
                    and self.vad
                    and hasattr(self.vad, "release_conn_resources")
            ):
                self.vad.release_conn_resources(self)

            # ClearopusCodec
            if hasattr(self, "_connection_opus_decoder"):
                try:
                    delattr(self, "_connection_opus_decoder")
                except Exception:
                    pass

            # Clear the audio buffer zone
            if hasattr(self, "audio_buffer"):
                self.audio_buffer.clear()

            # Cancel the timeout task if it is still running.
            if self.timeout_task and not self.timeout_task.done():
                self.timeout_task.cancel()
                try:
                    await self.timeout_task
                except asyncio.CancelledError:
                    pass
                self.timeout_task = None

            # CancelAECCache Cleaning Task
            if hasattr(self, "_aec_cache_cleanup_task") and self._aec_cache_cleanup_task and not self._aec_cache_cleanup_task.done():
                self._aec_cache_cleanup_task.cancel()
                try:
                    await self._aec_cache_cleanup_task
                except asyncio.CancelledError:
                    pass
                self._aec_cache_cleanup_task = None

            # ClearAECCache
            if hasattr(self, "aec_audio_cache"):
                self.aec_audio_cache.clear()
                self.aec_audio_cache_time.clear()

            # Clean up tool processor resources
            if hasattr(self, "func_handler") and self.func_handler:
                try:
                    await self.func_handler.cleanup()
                except Exception as cleanup_error:
                    self.logger.bind(tag=TAG).error(
                        f"Error cleaning tool processor: {cleanup_error}"
                    )

            # Trigger cessation event
            if self.stop_event:
                self.stop_event.set()

            # Empty Task Queue
            self.clear_queues(include_reports=True)

            # CloseWebSocketConnection
            try:
                if ws:
                    # Check safely.WebSocketStatus and Close
                    try:
                        if hasattr(ws, "closed") and not ws.closed:
                            await ws.close()
                        elif hasattr(ws, "state") and ws.state.name != "CLOSED":
                            await ws.close()
                        else:
                            # If notclosedProperties, directly try to close
                            await ws.close()
                    except Exception:
                        # If closing fails, ignore error
                        pass
                elif self.websocket:
                    try:
                        if (
                                hasattr(self.websocket, "closed")
                                and not self.websocket.closed
                        ):
                            await self.websocket.close()
                        elif (
                                hasattr(self.websocket, "state")
                                and self.websocket.state.name != "CLOSED"
                        ):
                            await self.websocket.close()
                        else:
                            # If notclosedProperties, directly try to close
                            await self.websocket.close()
                    except Exception:
                        # If closing fails, ignore error
                        pass
            except Exception as ws_error:
                self.logger.bind(tag=TAG).error(f"WebSocket connection error while closing: {ws_error}")

            if self.tts:
                await self.tts.close()
            if self.asr:
                await self.asr.close()

            # Final closing of the thread pool (avoiding obstruction)
            if self.executor:
                try:
                    self.executor.shutdown(wait=False)
                except Exception as executor_error:
                    self.logger.bind(tag=TAG).error(
                        f"Error closing thread pool: {executor_error}"
                    )
                self.executor = None
            self.logger.bind(tag=TAG).info("Connection resource released")
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Error closing connection: {e}")
        finally:
            # Ensure that stop events are set
            if self.stop_event:
                self.stop_event.set()

    def clear_queues(self, *, include_reports=False):
        """Interrupts only to clear playlists; discards pending reporting records when the connection is disconnected."""
        if include_reports:
            while True:
                try:
                    self.report_queue.get_nowait()
                except queue.Empty:
                    break
                self.report_queue.task_done()
        if self.tts:
            self.logger.bind(tag=TAG).debug(
                f"Start cleaning up.: TTSQueue Size={self.tts.tts_text_queue.qsize()}, Audio Queue Size={self.tts.tts_audio_queue.qsize()}"
            )

            # Clear Queue with Non-obstruction
            for q in [
                self.tts.tts_text_queue,
                self.tts.tts_audio_queue,
            ]:
                if not q:
                    continue
                while True:
                    try:
                        q.get_nowait()
                    except queue.Empty:
                        break

            # Reset audio stream controller (cancellation of backstage tasks and clear queue)
            if hasattr(self, "audio_rate_controller") and self.audio_rate_controller:
                self.audio_rate_controller.reset()
                self.logger.bind(tag=TAG).debug("Reset Audio Stream controller")

            self.logger.bind(tag=TAG).debug(
                f"Liquidation: TTSQueue Size={self.tts.tts_text_queue.qsize()}, Audio Queue Size={self.tts.tts_audio_queue.qsize()}"
            )

    def reset_audio_states(self):
        """
        Reset all audio-related states(VAD + ASR)
        """
        # Reset VAD states
        self.client_audio_buffer.clear()
        self.client_have_voice = False
        self.client_voice_stop = False
        self.client_voice_window.clear()
        self.last_is_voice = False
        self.vad_last_voice_time = 0.0

        # Clear ASR buffers
        self.asr_audio.clear()

        self.logger.bind(tag=TAG).debug("All audio states reset.")

    def chat_and_close(self, text):
        """Chat with the user and then close the connection"""
        try:
            # Use the existing chat method
            self.chat(text)

            # After chat is complete, close the connection
            self.close_after_chat = True
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Chat and close error: {str(e)}")

    async def _check_timeout(self):
        """Check connection timeout"""
        try:
            while not self.stop_event.is_set():
                last_activity_time = self.last_activity_time
                if self.need_bind:
                    last_activity_time = self.first_activity_time

                # Check if time is exceeded (only if the time stamp is initialized)
                if last_activity_time > 0.0:
                    current_time = time.time() * 1000
                    if current_time - last_activity_time > self.timeout_seconds * 1000:
                        if not self.stop_event.is_set():
                            self.logger.bind(tag=TAG).info("Connection timed out, ready to close.")
                            # Set stop events to prevent duplication
                            self.stop_event.set()
                            # Use try-except Packaging off operations to ensure that they are not blocked by anomalies
                            try:
                                await self.close(self.websocket)
                            except Exception as close_error:
                                self.logger.bind(tag=TAG).error(
                                    f"Error closing connection over time: {close_error}"
                                )
                        break
                # Every10We'll check every second.
                await asyncio.sleep(10)
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Overtime check job error: {e}")
        finally:
            self.logger.bind(tag=TAG).info("Timeout check quit")

    async def _check_aec_cache_expiry(self):
        """Regularly clear expiredAECCache"""
        try:
            while not self.stop_event.is_set():
                if hasattr(self, "aec_audio_cache") and self.aec_audio_cache:
                    current_time = time.time()
                    expired_keys = [
                        ts for ts, cache_time in list(self.aec_audio_cache_time.items())
                        if current_time - cache_time > 120  #2The minutes expire
                    ]
                    for ts in expired_keys:
                        self.aec_audio_cache.pop(ts, None)
                        self.aec_audio_cache_time.pop(ts, None)
                    if expired_keys:
                        self.logger.bind(tag=TAG).debug(f"[AEC] Clear Expired Cache {len(expired_keys)} Article")
                # Every30I'll check it out in seconds.
                await asyncio.sleep(30)
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"AECCache cleanup task error: {e}")

    @staticmethod
    def _extract_direct_answer_response(arguments_str):
        """From direct_answer in the response value.
        Use Priority json.loads Standard resolution, flow phase fallback To string extraction.
        """
        if not arguments_str:
            return ""
        # Priority trial criteria JSON Parsing (for complete and in the correct format) JSON）
        try:
            data = json.loads(arguments_str)
            if isinstance(data, dict) and "response" in data:
                return data["response"]
        except (json.JSONDecodeError, TypeError):
            pass
        # Fallback: Fluid Phase JSON Possible incomplete, use string extraction
        marker = '"response": "'
        idx = arguments_str.find(marker)
        if idx < 0:
            marker = '"response":"'
            idx = arguments_str.find(marker)
        if idx < 0:
            return ""
        start = idx + len(marker)
        raw = arguments_str[start:]
        # Get the end. JSON Closed symbol (if complete)
        if raw.endswith('"}'):
            raw = raw[:-2]
        elif raw.endswith('"'):
            raw = raw[:-1]
        # Process JSON Conversion
        raw = raw.replace('\\"', '"').replace('\\n', '\n').replace('\\\\', '\\')
        return raw

    @staticmethod
    def _clean_response_garbage(text):
        """Remove stray JSON-closing characters from generated responses.

        Models sometimes include characters such as `）"}}` or `'})` in the
        response. These are not part of the spoken text and should be removed.
        """
        if not text:
            return text
        # Clean up the independent line. JSON Closed garbage (e.g. ）"}}  '}}  "}}  }}  } ）
        _garbage_chars = frozenset('")\'}）')
        lines = text.split('\n')
        cleaned = []
        for line in lines:
            stripped = line.strip()
            if stripped and len(stripped) <= 8 and all(c in _garbage_chars for c in stripped):
                continue
            cleaned.append(line)
        result = '\n'.join(cleaned)
        # Clear the last remaining. JSON Closed symbol
        result = re.sub(r'["\'}\]]+$', '', result.rstrip()).rstrip()
        return result

    def _merge_tool_calls(self, tool_calls_list, tools_call):
        """Merge Tool Call List

        Args:
            tool_calls_list: Collected Tool Call List
            tools_call: New tool call
        """
        for tool_call in tools_call:
            tool_index = getattr(tool_call, "index", None)
            if tool_index is None:
                if tool_call.function.name:
                    # Yeah. function_name, Note is a new tool call
                    tool_index = len(tool_calls_list)
                else:
                    tool_index = len(tool_calls_list) - 1 if tool_calls_list else 0

            # Make sure the list has enough places
            if tool_index >= len(tool_calls_list):
                tool_calls_list.append({"id": "", "name": "", "arguments": ""})

            # Update Tool Call Information
            if tool_call.id:
                tool_calls_list[tool_index]["id"] = tool_call.id
            if tool_call.function.name:
                tool_calls_list[tool_index]["name"] = tool_call.function.name
            if tool_call.function.arguments:
                tool_calls_list[tool_index]["arguments"] += tool_call.function.arguments
