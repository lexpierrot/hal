"""Tests for the device registry."""

from __future__ import annotations

import pytest

from hal.core.events import EventBus
from hal.core.registry import DeviceRegistry
from hal.exceptions import DeviceError, DeviceOfflineError
from hal.models.device import DeviceCommand
from hal.plugins_builtin.simulated.devices import SimulatedLight, SimulatedTV


@pytest.fixture
def registry() -> DeviceRegistry:
    return DeviceRegistry(EventBus())


@pytest.fixture
def light() -> SimulatedLight:
    return SimulatedLight("test_light", "Test Light", "Living Room")


@pytest.fixture
def tv() -> SimulatedTV:
    return SimulatedTV("test_tv", "Test TV", "Living Room")


class TestDeviceRegistry:
    def test_register_and_list(self, registry: DeviceRegistry, light: SimulatedLight) -> None:
        registry.register(light)
        devices = registry.list_devices()
        assert len(devices) == 1
        assert devices[0].device_id == "test_light"
        assert devices[0].name == "Test Light"

    def test_get_by_id(self, registry: DeviceRegistry, light: SimulatedLight) -> None:
        registry.register(light)
        found = registry.get("test_light")
        assert found is not None
        assert found.device_id == "test_light"

    def test_get_by_name(self, registry: DeviceRegistry, light: SimulatedLight) -> None:
        registry.register(light)
        found = registry.get_by_name("test light")
        assert found is not None
        assert found.device_id == "test_light"

    def test_get_by_name_partial(self, registry: DeviceRegistry, light: SimulatedLight) -> None:
        registry.register(light)
        found = registry.get_by_name("test")
        assert found is not None

    def test_unregister(self, registry: DeviceRegistry, light: SimulatedLight) -> None:
        registry.register(light)
        registry.unregister("test_light")
        assert registry.get("test_light") is None
        assert len(registry.list_devices()) == 0

    @pytest.mark.asyncio
    async def test_execute_turn_on(self, registry: DeviceRegistry, light: SimulatedLight) -> None:
        registry.register(light)
        cmd = DeviceCommand(device_id="test_light", action="turn_on", params={})
        result = await registry.execute(cmd)
        assert result["status"] == "ok"
        assert light.state.is_on is True

    @pytest.mark.asyncio
    async def test_execute_set_brightness(self, registry: DeviceRegistry, light: SimulatedLight) -> None:
        registry.register(light)
        cmd = DeviceCommand(device_id="test_light", action="set_brightness", params={"brightness": 75})
        await registry.execute(cmd)
        assert light.state.brightness == 75

    @pytest.mark.asyncio
    async def test_execute_by_name(self, registry: DeviceRegistry, light: SimulatedLight) -> None:
        registry.register(light)
        cmd = DeviceCommand(device_id="Test Light", action="turn_on", params={})
        result = await registry.execute(cmd)
        assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_execute_unknown_device(self, registry: DeviceRegistry) -> None:
        cmd = DeviceCommand(device_id="nonexistent", action="turn_on", params={})
        with pytest.raises(DeviceError, match="Device not found"):
            await registry.execute(cmd)

    def test_list_states(self, registry: DeviceRegistry, light: SimulatedLight, tv: SimulatedTV) -> None:
        registry.register(light)
        registry.register(tv)
        states = registry.list_states()
        assert len(states) == 2
