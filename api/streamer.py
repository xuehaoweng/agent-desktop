import asyncio
import threading
from typing import Callable


class StreamRunner:
    """Runs async generators in a background thread."""

    def __init__(self):
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._running = False

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def _run_loop(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def stop(self):
        if self._loop and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)
        self._running = False

    def run_async(
        self,
        coro,
        on_chunk: Callable[[dict], None],
        on_done: Callable[[], None] | None = None,
    ):
        """Schedule an async generator. Returns a Handle that can cancel it."""
        if not self._loop:
            raise RuntimeError("StreamRunner not started")

        cancel_flag = {"cancelled": False}

        async def _wrapped():
            try:
                async for chunk in coro:
                    if cancel_flag["cancelled"]:
                        break
                    if on_chunk:
                        on_chunk(chunk)
            except asyncio.CancelledError:
                pass
            except Exception as e:
                if on_chunk:
                    on_chunk({"type": "error", "data": f"\n[Pipeline error: {e}]"})
            finally:
                if on_done:
                    on_done()

        future = asyncio.run_coroutine_threadsafe(_wrapped(), self._loop)
        return StreamHandle(future, cancel_flag, self._loop)


class StreamHandle:
    """Handle returned by run_async — exposes cancel()."""

    def __init__(self, future, cancel_flag: dict, loop: asyncio.AbstractEventLoop):
        self._future = future
        self._cancel_flag = cancel_flag
        self._loop = loop

    def cancel(self):
        """Cooperatively cancel the running task."""
        self._cancel_flag["cancelled"] = True
        if not self._future.done() and self._loop and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._future.cancel)

    def done(self) -> bool:
        return self._future.done()
