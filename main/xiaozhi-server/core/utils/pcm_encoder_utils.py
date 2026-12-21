"""PCM Straight through framers, interfaces and OpusEncoderUtils Alignment for PCM Connect as opus_encoder Use"""


class PcmFrameEncoder:
    """Put PCM Cut into a fixed frame and turn back. Do not encode.

    Raises:
        ValueError: Invalid frame parameter (bytes per frame) <= 0）
    """

    def __init__(self, sample_rate: int, channels: int = 1, frame_size_ms: int = 60):
        self.sample_rate = sample_rate
        self.channels = channels
        self.frame_size_ms = frame_size_ms
        self.frame_bytes = int(sample_rate * frame_size_ms / 1000) * channels * 2
        if self.frame_bytes <= 0:
            raise ValueError(
                f"Invalid PCM Frame Arguments: sample_rate={sample_rate}, "
                f"channels={channels}, frame_size_ms={frame_size_ms} "
                f"(Bytes per frame={self.frame_bytes})"
            )
        self.buffer = bytearray()
        self._offset = 0  #Consuming the cursor without moving the buffer

    def encode_pcm_to_opus_stream(self, pcm_data, end_of_stream=False, callback=None):
        """Press frame back to naked. PCM（Method Name and Opus The encoder is consistent and can be replaced directly)"""
        if pcm_data:
            self.buffer.extend(pcm_data)

        frame_bytes = self.frame_bytes
        buf = self.buffer
        pos = self._offset
        end = len(buf)
        while pos + frame_bytes <= end:
            if callback:
                callback(bytes(buf[pos : pos + frame_bytes]))
            pos += frame_bytes

        # End-of-state silence
        if end_of_stream and pos < end:
            frame = bytes(buf[pos:end]) + b"\x00" * (frame_bytes - (end - pos))
            self.buffer.clear()
            self._offset = 0
            if callback:
                callback(frame)
            return

        self._offset = pos
        # Shrink buffers at halfway through the cursor
        if pos and pos * 2 >= len(buf):
            del buf[:pos]
            self._offset = 0

    def reset_state(self):
        self.buffer.clear()
        self._offset = 0

    def close(self):
        self.buffer.clear()
        self._offset = 0

    def encode_pcm_stream(self, pcm_data, end_of_stream=False, callback=None):
        """Alien name: Supply PCM Semantic Call, Forward encode_pcm_to_opus_stream"""
        return self.encode_pcm_to_opus_stream(pcm_data, end_of_stream, callback)
