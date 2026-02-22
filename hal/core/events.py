"""Internal async event bus for in-process pub/sub."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any, Callable, Coroutine

import structlog

log = structlog.stdlib.get_logger()

EventHandler = Callable[..., Coroutine[Any, Any, None]]


class EventBus:
    """Lightweight async pub/sub for internal event routing."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)

    def on(self, event_type: str, handler: EventHandler) -> None:
        """Subscribe a handler to an event type."""
        self._handlers[event_type].append(handler)

    def off(self, event_type: str, handler: EventHandler) -> None:
        """Unsubscribe a handler."""
        handlers = self._handlers.get(event_type, [])
        if handler in handlers:
            handlers.remove(handler)

    async def emit(self, event_type: str, **data: Any) -> None:
        """Emit an event, calling all subscribed handlers concurrently."""
        handlers = self._handlers.get(event_type, [])
        if not handlers:
            return

        log.debug("event.emit", event_type=event_type, handler_count=len(handlers))
        results = await asyncio.gather(
            *(h(**data) for h in handlers),
            return_exceptions=True,
        )
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                log.error(
                    "event.handler.error",
                    event_type=event_type,
                    handler=handlers[i].__qualname__,
                    error=str(result),
                )
