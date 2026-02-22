"""Automation condition evaluation."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

import structlog

from hal.models.automation import Condition

if TYPE_CHECKING:
    from hal.core.context import AppContext

log = structlog.stdlib.get_logger()


async def evaluate_condition(condition: Condition, ctx: AppContext) -> bool:
    """Evaluate a single condition. Returns True if the condition passes."""
    match condition.type:
        case "state":
            return await _eval_state(condition.config, ctx)
        case "time_range":
            return _eval_time_range(condition.config)
        case "and":
            sub_conditions = condition.config.get("conditions", [])
            return all(
                await evaluate_condition(Condition(**c), ctx) for c in sub_conditions
            )
        case "or":
            sub_conditions = condition.config.get("conditions", [])
            return any(
                await evaluate_condition(Condition(**c), ctx) for c in sub_conditions
            )
        case _:
            log.warning("automation.condition.unknown", type=condition.type)
            return True  # Unknown conditions pass by default


async def _eval_state(config: dict[str, Any], ctx: AppContext) -> bool:
    """Check if a device attribute matches an expected value."""
    registry = ctx.device_registry
    if not registry:
        return False

    device_id = config.get("device_id", "")
    device = registry.get(device_id) or registry.get_by_name(device_id)
    if not device:
        return False

    attr = config.get("attribute", "is_on")
    expected = config.get("value")
    actual = getattr(device.state, attr, None)
    return actual == expected


def _eval_time_range(config: dict[str, Any]) -> bool:
    """Check if current time is within a time range."""
    now = datetime.now().time()
    after_str = config.get("after", "00:00")
    before_str = config.get("before", "23:59")

    after = datetime.strptime(after_str, "%H:%M").time()
    before = datetime.strptime(before_str, "%H:%M").time()

    if after <= before:
        return after <= now <= before
    else:
        # Wraps midnight (e.g., 22:00 - 06:00)
        return now >= after or now <= before
