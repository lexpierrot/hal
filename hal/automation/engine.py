"""Automation rule evaluation engine."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import structlog

from hal.models.automation import AutomationRule
from hal.models.device import DeviceCommand

if TYPE_CHECKING:
    from hal.core.context import AppContext

log = structlog.stdlib.get_logger()


class AutomationEngine:
    """Evaluates and executes automation rules."""

    def __init__(self, ctx: AppContext) -> None:
        self._ctx = ctx
        self._rules: dict[str, AutomationRule] = {}

    def add_rule(self, rule: AutomationRule) -> None:
        self._rules[rule.rule_id] = rule
        log.info("automation.rule.added", rule_id=rule.rule_id, name=rule.name)

    def remove_rule(self, rule_id: str) -> None:
        if rule_id in self._rules:
            del self._rules[rule_id]
            log.info("automation.rule.removed", rule_id=rule_id)

    def get_rule(self, rule_id: str) -> AutomationRule | None:
        return self._rules.get(rule_id)

    def list_rules(self) -> list[AutomationRule]:
        return list(self._rules.values())

    async def evaluate_state_triggers(self, device_id: str, state: dict[str, Any]) -> None:
        """Check all rules for state-based triggers matching this device change."""
        for rule in self._rules.values():
            if not rule.enabled:
                continue
            for trigger in rule.triggers:
                if trigger.type != "state":
                    continue
                if trigger.config.get("device_id") != device_id:
                    continue
                attr = trigger.config.get("attribute", "is_on")
                expected = trigger.config.get("to")
                if expected is not None and state.get(attr) == expected:
                    if await self._check_conditions(rule):
                        await self._execute_actions(rule)

    async def evaluate_event_triggers(self, event_type: str, **data: Any) -> None:
        """Check all rules for event-based triggers."""
        for rule in self._rules.values():
            if not rule.enabled:
                continue
            for trigger in rule.triggers:
                if trigger.type != "event":
                    continue
                if trigger.config.get("event_type") == event_type:
                    if await self._check_conditions(rule):
                        await self._execute_actions(rule)

    async def _check_conditions(self, rule: AutomationRule) -> bool:
        """Evaluate all conditions for a rule. Returns True if all pass."""
        from hal.automation.conditions import evaluate_condition

        for condition in rule.conditions:
            if not await evaluate_condition(condition, self._ctx):
                return False
        return True

    async def _execute_actions(self, rule: AutomationRule) -> None:
        """Execute all actions for a triggered rule."""
        from datetime import datetime

        from hal.automation.actions import execute_action

        log.info("automation.triggered", rule_id=rule.rule_id, name=rule.name)
        rule.last_triggered = datetime.now()

        for action in rule.actions:
            try:
                await execute_action(action, self._ctx)
            except Exception:
                log.error(
                    "automation.action.failed",
                    rule_id=rule.rule_id,
                    action_type=action.type,
                    exc_info=True,
                )
