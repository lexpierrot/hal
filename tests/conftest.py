"""Shared test fixtures."""

from __future__ import annotations

import pytest

from hal.config import HalConfig
from hal.core.context import AppContext
from hal.core.events import EventBus
from hal.core.registry import DeviceRegistry


@pytest.fixture
def config() -> HalConfig:
    return HalConfig()


@pytest.fixture
def event_bus() -> EventBus:
    return EventBus()


@pytest.fixture
def device_registry(event_bus: EventBus) -> DeviceRegistry:
    return DeviceRegistry(event_bus)


@pytest.fixture
def ctx(config: HalConfig, event_bus: EventBus, device_registry: DeviceRegistry) -> AppContext:
    return AppContext(
        config=config,
        event_bus=event_bus,
        device_registry=device_registry,
    )
