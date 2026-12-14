"""Serial ownership of the Gemini browser across profiles."""

import asyncio
from contextlib import asynccontextmanager


class BrowserScheduler:
    """Queue interactive work in arrival order and skip background work when busy."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._waiting = 0

    def waiting(self) -> bool:
        return self._waiting > 0

    def busy(self) -> bool:
        return self._lock.locked() or self.waiting()

    @asynccontextmanager
    async def lease(self, *, background: bool = False):
        if background and self.busy():
            yield False
            return
        self._waiting += 1
        try:
            await self._lock.acquire()
        finally:
            self._waiting -= 1
        try:
            yield True
        finally:
            self._lock.release()
