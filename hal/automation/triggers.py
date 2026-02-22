"""Automation trigger types and registration."""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from hal.models.automation import AutomationRule, TriggerType

if TYPE_CHECKING:
    from hal.automation.engine import AutomationEngine
    from hal.core.context import AppContext

log = structlog.stdlib.get_logger()


def register_time_triggers(engine: AutomationEngine, ctx: AppContext) -> None:
    """Register cron-based time triggers with the scheduler."""
    from hal.core.scheduler import Scheduler

    scheduler: Scheduler | None = ctx.get("scheduler")
    if not scheduler:
        return

    for rule in engine.list_rules():
        if not rule.enabled:
            continue
        for trigger in rule.triggers:
            if trigger.type != TriggerType.TIME:
                continue
            cron_expr = trigger.config.get("cron")
            if cron_expr:

                async def _fire(r: AutomationRule = rule) -> None:
                    await engine.evaluate_event_triggers("time_trigger", rule_id=r.rule_id)

                scheduler.add(f"rule_{rule.rule_id}", cron_expr, _fire)
                log.info(
                    "automation.time_trigger.registered",
                    rule_id=rule.rule_id,
                    cron=cron_expr,
                )


def register_state_triggers(engine: AutomationEngine, ctx: AppContext) -> None:
    """Register state-change listeners on the event bus."""
    event_bus = ctx.event_bus
    if not event_bus:
        return

    async def _on_state_change(device_id: str = "", state: dict = {}, **kw: object) -> None:
        await engine.evaluate_state_triggers(device_id, state)

    event_bus.on("device.state_changed", _on_state_change)
    log.info("automation.state_triggers.registered")
