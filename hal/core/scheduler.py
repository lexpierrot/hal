"""Simple async cron scheduler for automation triggers."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Coroutine, Any

import structlog

log = structlog.stdlib.get_logger()

ScheduledCallback = Callable[[], Coroutine[Any, Any, None]]


@dataclass
class ScheduledJob:
    name: str
    cron_expr: str
    callback: ScheduledCallback
    enabled: bool = True


class Scheduler:
    """Async scheduler that evaluates cron expressions each minute."""

    def __init__(self) -> None:
        self._jobs: list[ScheduledJob] = []
        self._task: asyncio.Task[None] | None = None

    def add(self, name: str, cron_expr: str, callback: ScheduledCallback) -> None:
        self._jobs.append(ScheduledJob(name=name, cron_expr=cron_expr, callback=callback))

    def remove(self, name: str) -> None:
        self._jobs = [j for j in self._jobs if j.name != name]

    async def start(self) -> None:
        self._task = asyncio.create_task(self._run(), name="scheduler")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _run(self) -> None:
        """Check cron expressions every 60 seconds."""
        while True:
            now = datetime.now()
            for job in self._jobs:
                if job.enabled and self._matches_cron(job.cron_expr, now):
                    log.info("scheduler.trigger", job=job.name)
                    try:
                        await job.callback()
                    except Exception:
                        log.error("scheduler.job.error", job=job.name, exc_info=True)
            # Sleep until the next minute boundary
            sleep_seconds = 60 - datetime.now().second
            await asyncio.sleep(sleep_seconds)

    @staticmethod
    def _matches_cron(expr: str, now: datetime) -> bool:
        """Simple cron matching (minute hour dom month dow). Supports * and integers."""
        parts = expr.split()
        if len(parts) != 5:
            return False

        fields = [now.minute, now.hour, now.day, now.month, now.weekday()]
        for part, current in zip(parts, fields):
            if part == "*":
                continue
            try:
                if int(part) != current:
                    return False
            except ValueError:
                return False
        return True
