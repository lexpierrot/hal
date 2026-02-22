"""Tests for the automation engine."""

from __future__ import annotations

import pytest

from hal.automation.engine import AutomationEngine
from hal.config import HalConfig
from hal.core.context import AppContext
from hal.core.events import EventBus
from hal.core.registry import DeviceRegistry
from hal.models.automation import Action, AutomationRule, Condition, Trigger, TriggerType
from hal.plugins_builtin.simulated.devices import SimulatedLight


@pytest.fixture
def ctx() -> AppContext:
    event_bus = EventBus()
    registry = DeviceRegistry(event_bus)
    return AppContext(
        config=HalConfig(),
        event_bus=event_bus,
        device_registry=registry,
    )


@pytest.fixture
def engine(ctx: AppContext) -> AutomationEngine:
    return AutomationEngine(ctx)


@pytest.fixture
def light(ctx: AppContext) -> SimulatedLight:
    light = SimulatedLight("test_light", "Test Light", "Room")
    assert ctx.device_registry is not None
    ctx.device_registry.register(light)
    return light


class TestAutomationEngine:
    def test_add_rule(self, engine: AutomationEngine) -> None:
        rule = AutomationRule(rule_id="r1", name="Test Rule")
        engine.add_rule(rule)
        assert engine.get_rule("r1") is not None
        assert len(engine.list_rules()) == 1

    def test_remove_rule(self, engine: AutomationEngine) -> None:
        rule = AutomationRule(rule_id="r1", name="Test Rule")
        engine.add_rule(rule)
        engine.remove_rule("r1")
        assert engine.get_rule("r1") is None

    @pytest.mark.asyncio
    async def test_state_trigger_fires(
        self, engine: AutomationEngine, light: SimulatedLight, ctx: AppContext
    ) -> None:
        # Create a rule that triggers when test_light turns on
        rule = AutomationRule(
            rule_id="r1",
            name="Light On Rule",
            triggers=[
                Trigger(
                    type=TriggerType.STATE,
                    config={"device_id": "test_light", "attribute": "is_on", "to": True},
                )
            ],
            actions=[
                Action(
                    type="device_command",
                    config={"device_id": "test_light", "action": "set_brightness", "params": {"brightness": 50}},
                )
            ],
        )
        engine.add_rule(rule)

        # Simulate state change
        await engine.evaluate_state_triggers("test_light", {"is_on": True})
        assert light.state.brightness == 50

    @pytest.mark.asyncio
    async def test_disabled_rule_does_not_fire(
        self, engine: AutomationEngine, light: SimulatedLight
    ) -> None:
        rule = AutomationRule(
            rule_id="r1",
            name="Disabled Rule",
            enabled=False,
            triggers=[
                Trigger(
                    type=TriggerType.STATE,
                    config={"device_id": "test_light", "attribute": "is_on", "to": True},
                )
            ],
            actions=[
                Action(
                    type="device_command",
                    config={"device_id": "test_light", "action": "set_brightness", "params": {"brightness": 10}},
                )
            ],
        )
        engine.add_rule(rule)
        await engine.evaluate_state_triggers("test_light", {"is_on": True})
        # Brightness should remain at default (100), not 10
        assert light.state.brightness == 100
