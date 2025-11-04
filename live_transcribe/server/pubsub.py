from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Set

log = logging.getLogger(__name__)


class EventBus:
    def __init__(self) -> None:
        self._loop: asyncio.AbstractEventLoop | None = None
        self._subs: Set[asyncio.Queue] = set()

    def attach_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def subscribe(self, maxsize: int = 1000) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
        self._subs.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subs.discard(q)

    async def _publish_async(self, event: Dict[str, Any]) -> None:
        dead: list[asyncio.Queue] = []
        for q in list(self._subs):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                log.debug("Dropping event for slow subscriber")
            except Exception:
                dead.append(q)
        for q in dead:
            self._subs.discard(q)

    def publish(self, event: Dict[str, Any]) -> None:
        if not self._loop:
            return
        try:
            asyncio.run_coroutine_threadsafe(self._publish_async(event), self._loop)
        except RuntimeError:
            # Loop closed or not ready
            pass

