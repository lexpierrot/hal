"""Tests for simulated devices."""

from __future__ import annotations

import pytest

from hal.plugins_builtin.simulated.devices import (
    SimulatedLight,
    SimulatedThermostat,
    SimulatedTV,
)


class TestSimulatedLight:
    @pytest.fixture
    def light(self) -> SimulatedLight:
        return SimulatedLight("sl1", "Sim Light", "Room")

    @pytest.mark.asyncio
    async def test_turn_on(self, light: SimulatedLight) -> None:
        await light.turn_on()
        assert light.state.is_on is True

    @pytest.mark.asyncio
    async def test_turn_off(self, light: SimulatedLight) -> None:
        await light.turn_on()
        await light.turn_off()
        assert light.state.is_on is False

    @pytest.mark.asyncio
    async def test_set_brightness(self, light: SimulatedLight) -> None:
        await light.set_brightness(50)
        assert light.state.brightness == 50
        assert light.state.is_on is True

    @pytest.mark.asyncio
    async def test_set_brightness_zero(self, light: SimulatedLight) -> None:
        await light.set_brightness(0)
        assert light.state.brightness == 0
        assert light.state.is_on is False

    @pytest.mark.asyncio
    async def test_set_color(self, light: SimulatedLight) -> None:
        await light.set_color(255, 128, 0)
        assert light.state.rgb == (255, 128, 0)

    @pytest.mark.asyncio
    async def test_set_color_temp(self, light: SimulatedLight) -> None:
        await light.set_color_temp(4000)
        assert light.state.color_temp == 4000

    @pytest.mark.asyncio
    async def test_execute_command(self, light: SimulatedLight) -> None:
        result = await light.execute_command("turn_on", {})
        assert result["status"] == "ok"
        assert light.state.is_on is True

    def test_capabilities(self, light: SimulatedLight) -> None:
        caps = light.capabilities
        assert "on_off" in caps
        assert "brightness" in caps

    def test_info(self, light: SimulatedLight) -> None:
        info = light.info
        assert info.device_id == "sl1"
        assert info.name == "Sim Light"
        assert info.plugin == "simulated"


class TestSimulatedThermostat:
    @pytest.fixture
    def thermo(self) -> SimulatedThermostat:
        return SimulatedThermostat("st1", "Sim Thermostat", "Hallway")

    @pytest.mark.asyncio
    async def test_set_temperature(self, thermo: SimulatedThermostat) -> None:
        await thermo.set_temperature(68.0)
        assert thermo.state.target_temperature == 68.0

    @pytest.mark.asyncio
    async def test_set_mode(self, thermo: SimulatedThermostat) -> None:
        await thermo.set_mode("cool")
        assert thermo.state.extra["mode"] == "cool"


class TestSimulatedTV:
    @pytest.fixture
    def tv(self) -> SimulatedTV:
        return SimulatedTV("stv1", "Sim TV", "Living Room")

    @pytest.mark.asyncio
    async def test_turn_on_off(self, tv: SimulatedTV) -> None:
        await tv.turn_on()
        assert tv.state.is_on is True
        await tv.turn_off()
        assert tv.state.is_on is False

    @pytest.mark.asyncio
    async def test_set_volume(self, tv: SimulatedTV) -> None:
        await tv.set_volume(50)
        assert tv.state.volume == 50

    @pytest.mark.asyncio
    async def test_set_input(self, tv: SimulatedTV) -> None:
        await tv.set_input("HDMI2")
        assert tv.state.input_source == "HDMI2"
