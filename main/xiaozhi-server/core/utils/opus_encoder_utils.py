"""
OpusEncoding Tool Class
WillPCMAudio Data Encoding AsOpusFormat
"""

import logging
import traceback
import numpy as np
from opuslib_next import Encoder
from opuslib_next import constants
from typing import Optional, Callable, Any

class OpusEncoderUtils:
    """PCMPresent.OpusEncoder for"""

    def __init__(self, sample_rate: int, channels: int, frame_size_ms: int):
        """
        InitializeOpusEncoder

        Args:
            sample_rate: Sample Rate (Hz)
            channels: Channels (1=Mono, 2=stereo)
            frame_size_ms: Frame Size (milliseconds)
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.frame_size_ms = frame_size_ms
        # Calculates the number of samples per frame = Sample Rate * Frame Size(milliseconds) / 1000
        self.frame_size = (sample_rate * frame_size_ms) // 1000
        # Total Frame Size = Number of samples per frame * Channels
        self.total_frame_size = self.frame_size * channels

        # Bitrate and complexity settings
        self.bitrate = 24000  #bps
        self.complexity = 10  #Top quality

        # The buffer zone was initially empty
        self.buffer = np.array([], dtype=np.int16)

        try:
            # CreateOpusEncoder
            self.encoder = Encoder(
                sample_rate, channels, constants.APPLICATION_AUDIO  #Audio Optimization Mode
            )
            self.encoder.bitrate = self.bitrate
            self.encoder.complexity = self.complexity
            self.encoder.signal = constants.SIGNAL_VOICE  #Voice signal optimization
        except Exception as e:
            logging.error(f"InitializeOpusEncoder failed: {e}")
            raise RuntimeError("Initialization failed") from e

    def reset_state(self):
        """Reset Encoder Status"""
        self.encoder.reset_state()
        self.buffer = np.array([], dtype=np.int16)

    def encode_pcm_to_opus_stream(self, pcm_data: bytes, end_of_stream: bool, callback: Callable[[Any], Any]):
        """
        WillPCMEncoding Data withOpusFormat, process in a fluent manner

        Args:
            pcm_data: PCMByte Data
            end_of_stream: Is the end of the flow,
            callback: opusApproach

        Returns:
            OpusPacket List
        """
        # Convert byte data toshortarray
        new_samples = self._convert_bytes_to_shorts(pcm_data)

        # VerifyPCMData
        self._validate_pcm_data(new_samples)

        # Add new data to the buffer zone
        self.buffer = np.append(self.buffer, new_samples)

        offset = 0

        # Process all complete frames
        while offset <= len(self.buffer) - self.total_frame_size:
            frame = self.buffer[offset : offset + self.total_frame_size]
            output = self._encode(frame)
            if output:
                callback(output)
            offset += self.total_frame_size

        # Keep unprocessed samples
        self.buffer = self.buffer[offset:]

        # Processing of remaining data at end of flow
        if end_of_stream and len(self.buffer) > 0:
            # Create last frame to use0Fill
            last_frame = np.zeros(self.total_frame_size, dtype=np.int16)
            last_frame[: len(self.buffer)] = self.buffer

            output = self._encode(last_frame)
            if output:
                callback(output)
            self.buffer = np.array([], dtype=np.int16)

    def _encode(self, frame: np.ndarray) -> Optional[bytes]:
        """Encoding a frame audio data"""
        try:
            # Encoder released. Skip code.
            if not hasattr(self, 'encoder') or self.encoder is None:
                return None
            # WillnumpyConvert array tobytes
            frame_bytes = frame.tobytes()
            # opuslibRequires input bytes to bechannels*2Multiple
            encoded = self.encoder.encode(frame_bytes, self.frame_size)
            return encoded
        except Exception as e:
            logging.error(f"OpusEncoding Failed: {e}")
            traceback.print_exc()
            return None

    def _convert_bytes_to_shorts(self, bytes_data: bytes) -> np.ndarray:
        """Convert bytes toshortarray (16bitsPCM)"""
        # Assume input is small bytes16bitsPCM
        return np.frombuffer(bytes_data, dtype=np.int16)

    def _validate_pcm_data(self, pcm_shorts: np.ndarray) -> None:
        """AuthenticationPCMValidity of data"""
        #16bitsPCMThe data range is -32768 Present. 32767
        if np.any((pcm_shorts < -32768) | (pcm_shorts > 32767)):
            invalid_samples = pcm_shorts[(pcm_shorts < -32768) | (pcm_shorts > 32767)]
            logging.warning(f"Found InvalidPCMSample: {invalid_samples[:5]}...")
            # In practical applications, you can choose to cut rather than throw anomalies
            # np.clip(pcm_shorts, -32768, 32767, out=pcm_shorts)

    def close(self):
        """Close encoder and release resources"""
        if hasattr(self, 'encoder') and self.encoder:
            try:
                del self.encoder
                self.encoder = None
            except Exception as e:
                logging.error(f"Error releasing Opus encoder: {e}")