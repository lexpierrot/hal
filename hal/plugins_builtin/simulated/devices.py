"""Simulated device implementations for testing."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog

from hal.devices.types import Light, Thermostat, TV
from hal.models.device import DeviceState

log = structlog.stdlib.get_logger()


class SimulatedLight(Light):
    """In-memory simulated light."""

    def __init__(self, device_id: str, name: str, room: str = "") -> None:
        super().__init__(device_id, name, plugin="simulated", room=room)
        self._state = DeviceState(device_id=device_id, is_on=False, brightness=100)

    @property
    def capabilities(self) -> list[str]:
        return ["on_off", "brightness", "color", "color_temp"]

    async def turn_on(self, **kwargs: Any) -> None:
        self._state.is_on = True
        self._state.timestamp = datetime.now()
        if "brightness" in kwargs:
            self._state.brightness = kwargs["brightness"]
        log.info("sim.light.on", device=self.name, brightness=self._state.brightness)

    async def turn_off(self) -> None:
        self._state.is_on = False
        self._state.timestamp = datetime.now()
        log.info("sim.light.off", device=self.name)

    async def set_brightness(self, brightness: int) -> None:
        self._state.brightness = max(0, min(100, brightness))
        self._state.is_on = brightness > 0
        self._state.timestamp = datetime.now()
        log.info("sim.light.brightness", device=self.name, brightness=brightness)

    async def set_color(self, r: int, g: int, b: int) -> None:
        self._state.rgb = (r, g, b)
        self._state.timestamp = datetime.now()
        log.info("sim.light.color", device=self.name, rgb=(r, g, b))

    async def set_color_temp(self, kelvin: int) -> None:
        self._state.color_temp = kelvin
        self._state.timestamp = datetime.now()
        log.info("sim.light.color_temp", device=self.name, kelvin=kelvin)


class SimulatedThermostat(Thermostat):
    """In-memory simulated thermostat."""

    def __init__(self, device_id: str, name: str, room: str = "") -> None:
        super().__init__(device_id, name, plugin="simulated", room=room)
        self._state = DeviceState(
            device_id=device_id,
            is_on=True,
            temperature=72.0,
            target_temperature=72.0,
            extra={"mode": "auto"},
        )

    @property
    def capabilities(self) -> list[str]:
        return ["temperature", "mode"]

    async def set_temperature(self, target: float) -> None:
        self._state.target_temperature = target
        self._state.timestamp = datetime.now()
        log.info("sim.thermostat.temp", device=self.name, target=target)

    async def set_mode(self, mode: str) -> None:
        self._state.extra["mode"] = mode
        self._state.timestamp = datetime.now()
        log.info("sim.thermostat.mode", device=self.name, mode=mode)


class SimulatedTV(TV):
    """In-memory simulated TV."""

    def __init__(self, device_id: str, name: str, room: str = "") -> None:
        super().__init__(device_id, name, plugin="simulated", room=room)
        self._state = DeviceState(
            device_id=device_id,
            is_on=False,
            volume=20,
            input_source="HDMI1",
        )

    @property
    def capabilities(self) -> list[str]:
        return ["on_off", "volume", "input"]

    async def turn_on(self) -> None:
        self._state.is_on = True
        self._state.timestamp = datetime.now()
        log.info("sim.tv.on", device=self.name)

    async def turn_off(self) -> None:
        self._state.is_on = False
        self._state.timestamp = datetime.now()
        log.info("sim.tv.off", device=self.name)

    async def set_volume(self, volume: int) -> None:
        self._state.volume = max(0, min(100, volume))
        self._state.timestamp = datetime.now()
        log.info("sim.tv.volume", device=self.name, volume=volume)

    async def set_input(self, input_name: str) -> None:
        self._state.input_source = input_name
        self._state.timestamp = datetime.now()
        log.info("sim.tv.input", device=self.name, input=input_name)
