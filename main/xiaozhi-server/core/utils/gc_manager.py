"""
GlobalGCManagement module
Regular waste recovery to avoid frequent triggersGCCaused byGILThe lock.
"""

import gc
import asyncio
import threading
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()


class GlobalGCManager:
    """Global Waste Recovery Manager"""

    def __init__(self, interval_seconds=300):
        """
        InitializeGCManager

        Args:
            interval_seconds: GCExecute interval (seconds), default300sec5min)
        """
        self.interval_seconds = interval_seconds
        self._task = None
        self._stop_event = asyncio.Event()
        self._lock = threading.Lock()

    async def start(self):
        """Start TimeGCTasks"""
        if self._task is not None:
            logger.bind(tag=TAG).warning("GCManager is already running")
            return

        logger.bind(tag=TAG).info(f"Start GlobalGCManager, Interval{self.interval_seconds}sec")
        self._stop_event.clear()
        self._task = asyncio.create_task(self._gc_loop())

    async def stop(self):
        """Stop TimeGCTasks"""
        if self._task is None:
            return

        logger.bind(tag=TAG).info("Stop GlobalGCManager")
        self._stop_event.set()

        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        self._task = None

    async def _gc_loop(self):
        """GCLoop Tasks"""
        try:
            while not self._stop_event.is_set():
                # Waiting to specify interval
                try:
                    await asyncio.wait_for(
                        self._stop_event.wait(), timeout=self.interval_seconds
                    )
                    # Ifstop_eventSeted, exit cycle
                    break
                except asyncio.TimeoutError:
                    # Timeout means execution.GCTime
                    pass

                # ImplementationGC
                await self._run_gc()

        except asyncio.CancelledError:
            logger.bind(tag=TAG).info("GCLoop Job Cancelled")
            raise
        except Exception as e:
            logger.bind(tag=TAG).error(f"GCLoop job anomaly: {e}")
        finally:
            logger.bind(tag=TAG).info("GCLoop Job Quit")

    async def _run_gc(self):
        """Execute Waste Recycling"""
        try:
            # Execute in online poolGC, Avoid blocking event cycle
            loop = asyncio.get_running_loop()

            def do_gc():
                with self._lock:
                    before = len(gc.get_objects())
                    collected = gc.collect()
                    after = len(gc.get_objects())
                    return before, collected, after

            before, collected, after = await loop.run_in_executor(None, do_gc)
            logger.bind(tag=TAG).debug(
                f"GlobalGCImplementation complete - Recovery Object: {collected}, "
                f"Number of objects: {before} -> {after}"
            )
        except Exception as e:
            logger.bind(tag=TAG).error(f"ImplementationGCError: {e}")


# Global Single
_gc_manager_instance = None


def get_gc_manager(interval_seconds=300):
    """
    Get GlobalGCManager instance (single mode)

    Args:
        interval_seconds: GCExecute interval (seconds), default300sec5min)

    Returns:
        GlobalGCManagerExamples
    """
    global _gc_manager_instance
    if _gc_manager_instance is None:
        _gc_manager_instance = GlobalGCManager(interval_seconds)
    return _gc_manager_instance
