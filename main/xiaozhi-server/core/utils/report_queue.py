import queue
import threading


class ReportQueue(queue.Queue):
    """Per-connection history backlog; never block speech on a slow reporter."""

    def __init__(self, capacity=64):
        try:
            size = int(capacity)
        except (TypeError, ValueError, OverflowError):
            size = 64
        super().__init__(maxsize=size if size > 0 else 64)
        self.dropped = 0
        self._offer_lock = threading.Lock()

    def offer(self, item, logger, context=""):
        """Enqueue an item; when full, discard the oldest to make room for the latest."""
        count = 0
        with self._offer_lock:
            try:
                self.put_nowait(item)
                return
            except queue.Full:
                pass
            # Making room must tolerate the consumer emptying the queue concurrently.
            try:
                self.get_nowait()
                self.task_done()
                self.dropped += 1
                count = self.dropped
            except queue.Empty:
                pass
            self.put_nowait(item)  #put must succeed while the lock is held
        if count and (count == 1 or count % 100 == 0):
            msg = f"Report queue full; discarded oldest item to make room, capacity={self.maxsize}, total discarded={count}"
            if context:
                msg += f", device={context}"
            logger.warning(msg)
