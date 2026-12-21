import time
import asyncio
from collections import deque
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()


class AudioRateController:
    """
    Audio speed controller - According to60msFrame length accurate control of audio transmission
    Addressing the problem of high and cumulative time errors
    """

    def __init__(self, frame_duration=60, send_delay=0):
        """
        Args:
            frame_duration: Single audio frame length (ms), default60ms
            send_delay: Custom send interval (ms).
                        0 = Press frame_duration (a) rhythm;
                        >0 = Press send_delay Rhythmics (the main route is not delayed, there is no pre-buffer)
        """
        # Fluid interval (ms):send_delay > 0 time config value, otherwise frame_duration
        self.interval_ms = send_delay if send_delay > 0 else frame_duration
        self.queue = deque()
        self.play_position = 0  #Virtual playspace (ms)
        self.start_timestamp = None  #Start time stamp (read-only, no change)
        self.pending_send_task = None
        self.logger = logger
        self.queue_empty_event = asyncio.Event()  #Queue emptied events
        self.queue_empty_event.set()  #peer
        self.queue_has_data_event = asyncio.Event()  #Queue data events
        self._last_queue_empty_time = 0  #Last queue emptied (seconds)

    def reset(self):
        """Reset controller status"""
        if self.pending_send_task and not self.pending_send_task.done():
            self.pending_send_task.cancel()
            # Once the mission is cancelled, the mission will be cleaned up at the next cycle of events, without blocking or waiting.

        self.queue.clear()
        self.play_position = 0
        self.start_timestamp = None  #Set by First Audio Package
        self._last_queue_empty_time = 0  #Reset Time
        # Related incident management
        self.queue_empty_event.set()
        self.queue_has_data_event.clear()

    def add_audio(self, opus_packet):
        """Add audio packages to queue"""
        # If the queue is empty, the time stamp needs to be adjusted to keep the playtime running
        # This way the newly added audio will not be played in advance while the tool is on call.
        # If the interval is short (<1Frame) indicates that it's a normal flow, and no reset
        if len(self.queue) == 0 and self.play_position > 0:
            elapsed_since_empty = (time.monotonic() - self._last_queue_empty_time) * 1000
            # Only more space.1It's a long frame."Pause recovery"
            if elapsed_since_empty >= self.interval_ms:
                self.start_timestamp = time.monotonic() - (self.play_position / 1000)
                self.logger.bind(tag=TAG).debug(
                    f"Queue back from empty, Reset Timetamp, Current Play Location: {self.play_position}ms, Interval: {elapsed_since_empty:.0f}ms"
                )

        self.queue.append(("audio", opus_packet))
        # Related incident management
        self.queue_empty_event.clear()
        self.queue_has_data_event.set()

    def add_message(self, message_callback):
        """
        Add message to queue (sent immediately, without playtime)

        Args:
            message_callback: Message Sendback Function async def()
        """
        if len(self.queue) == 0 and self.play_position > 0:
            elapsed_since_empty = (time.monotonic() - self._last_queue_empty_time) * 1000
            if elapsed_since_empty >= self.interval_ms:
                self.start_timestamp = time.monotonic() - (self.play_position / 1000)
                self.logger.bind(tag=TAG).debug(
                    f"Queue back from empty, Reset Timetamp, Current Play Location: {self.play_position}ms, Interval: {elapsed_since_empty:.0f}ms"
                )

        self.queue.append(("message", message_callback))
        # Related incident management
        self.queue_empty_event.clear()
        self.queue_has_data_event.set()

    def _get_elapsed_ms(self):
        """Retrieving time already passed (ms)"""
        if self.start_timestamp is None:
            return 0
        return (time.monotonic() - self.start_timestamp) * 1000

    async def check_queue(self, send_audio_callback):
        """
        Check queues and send audio on time/Message

        Args:
            send_audio_callback: Revert function for sending audio async def(opus_packet)
        """
        while self.queue:
            item = self.queue[0]
            item_type = item[0]

            if item_type == "message":
                # Message type: Send immediately, without playing time
                _, message_callback = item
                self.queue.popleft()
                try:
                    await message_callback()
                except Exception as e:
                    self.logger.bind(tag=TAG).error(f"Error processing the audio rate controller: {e}")
                    raise

            elif item_type == "audio":
                if self.start_timestamp is None:
                    self.start_timestamp = time.monotonic()

                _, opus_packet = item

                # Cycle waiting until time arrives
                while True:
                    # Calculate time difference
                    elapsed_ms = self._get_elapsed_ms()
                    output_ms = self.play_position

                    if elapsed_ms < output_ms:
                        # It's not yet time to send.
                        wait_ms = output_ms - elapsed_ms

                        # Continue the examination after waiting (permissed)
                        try:
                            await asyncio.sleep(wait_ms / 1000)
                        except asyncio.CancelledError:
                            self.logger.bind(tag=TAG).debug("Audio sent job cancelled")
                            raise
                        # Recheck time after waiting (cycle back) while True）
                    else:
                        # Time's up. Jump out of the waiting loop.
                        break

                # Time is up, remove and send from the queue
                self.queue.popleft()
                self.play_position += self.interval_ms
                try:
                    await send_audio_callback(opus_packet)
                except Exception as e:
                    self.logger.bind(tag=TAG).error(f"Failed to send audio: {e}")
                    raise

        # Queue to clear event after processing
        self.queue_empty_event.set()
        self.queue_has_data_event.clear()
        self._last_queue_empty_time = time.monotonic()  #Record Queue Clear Time

    def start_sending(self, send_audio_callback):
        """
        Start a step-sending task

        Args:
            send_audio_callback: Revert function for sending audio

        Returns:
            asyncio.Task: Send Tasks
        """

        async def _send_loop():
            try:
                while True:
                    # Waiting for Queue Data Event, No Query Pending OccupancyCPU
                    await self.queue_has_data_event.wait()

                    await self.check_queue(send_audio_callback)
            except asyncio.CancelledError:
                self.logger.bind(tag=TAG).debug("Audio sending loop stopped")
            except Exception as e:
                self.logger.bind(tag=TAG).error(f"Audio transmission cycle abnormal.: {e}")

        self.pending_send_task = asyncio.create_task(_send_loop())
        return self.pending_send_task

    def stop_sending(self):
        """Organisation"""
        if self.pending_send_task and not self.pending_send_task.done():
            self.pending_send_task.cancel()
            self.logger.bind(tag=TAG).debug("Could not close temporary folder: %s")
