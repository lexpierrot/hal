"""Tests for automation conditions."""

from __future__ import annotations

import pytest

from hal.automation.conditions import evaluate_condition
from hal.config import HalConfig
from hal.core.context import AppContext
from hal.core.events import EventBus
from hal.core.registry import DeviceRegistry
from hal.models.automation import Condition
from hal.plugins_builtin.simulated.devices import SimulatedLight


@pytest.fixture
def ctx() -> AppContext:
    event_bus = EventBus()
    registry = DeviceRegistry(event_bus)
    ctx = AppContext(config=HalConfig(), event_bus=event_bus, device_registry=registry)
    light = SimulatedLight("test_light", "Test Light")
    registry.register(light)
    return ctx


class TestConditions:
    @pytest.mark.asyncio
    async def test_state_condition_true(self, ctx: AppContext) -> None:
        # Light is off by default
        cond = Condition(
            type="state",
            config={"device_id": "test_light", "attribute": "is_on", "value": False},
        )
        assert await evaluate_condition(cond, ctx) is True

    @pytest.mark.asyncio
    async def test_state_condition_false(self, ctx: AppContext) -> None:
        cond = Condition(
            type="state",
            config={"device_id": "test_light", "attribute": "is_on", "value": True},
        )
        assert await evaluate_condition(cond, ctx) is False

    @pytest.mark.asyncio
    async def test_time_range_condition(self, ctx: AppContext) -> None:
        # Just verify it doesn't crash — actual result depends on current time
        cond = Condition(
            type="time_range",
            config={"after": "00:00", "before": "23:59"},
        )
        result = await evaluate_condition(cond, ctx)
        assert result is True

    @pytest.mark.asyncio
    async def test_unknown_condition_passes(self, ctx: AppContext) -> None:
        cond = Condition(type="unknown_type", config={})
        assert await evaluate_condition(cond, ctx) is True
