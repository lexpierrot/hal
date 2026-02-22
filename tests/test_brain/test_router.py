"""Tests for the intent router."""

from __future__ import annotations

import pytest

from hal.brain.router import IntentRouter
from hal.config import HalConfig
from hal.core.context import AppContext
from hal.core.events import EventBus
from hal.core.registry import DeviceRegistry


@pytest.fixture
def ctx() -> AppContext:
    return AppContext(
        config=HalConfig(),
        event_bus=EventBus(),
        device_registry=DeviceRegistry(EventBus()),
    )


@pytest.fixture
def router(ctx: AppContext) -> IntentRouter:
    return IntentRouter(config=ctx.config.brain, ctx=ctx)


class TestIntentRouter:
    def test_simple_light_command(self, router: IntentRouter) -> None:
        assert router.route("turn on the lights") == "ollama"

    def test_simple_brightness(self, router: IntentRouter) -> None:
        assert router.route("set brightness to 50") == "ollama"

    def test_simple_temperature(self, router: IntentRouter) -> None:
        assert router.route("set temperature to 72") == "ollama"

    def test_simple_tv_command(self, router: IntentRouter) -> None:
        assert router.route("turn off the TV") == "ollama"

    def test_complex_planning(self, router: IntentRouter) -> None:
        assert router.route("plan my evening routine") == "claude"

    def test_complex_scheduling(self, router: IntentRouter) -> None:
        assert router.route("every day at sunset dim the lights") == "claude"

    def test_complex_reasoning(self, router: IntentRouter) -> None:
        assert router.route("what should I do about the energy bill") == "claude"

    def test_general_question(self, router: IntentRouter) -> None:
        assert router.route("what is the meaning of life") == "claude"
