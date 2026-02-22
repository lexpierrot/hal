"""Device type-specific abstract base classes."""

from __future__ import annotations

from abc import abstractmethod
from typing import Any

from hal.devices.base import AbstractDevice
from hal.models.device import DeviceType


class Light(AbstractDevice):
    """ABC for lights (Hue, Govee, etc.)."""

    def __init__(self, device_id: str, name: str, plugin: str, room: str = "") -> None:
        super().__init__(device_id, name, DeviceType.LIGHT, plugin, room)

    @abstractmethod
    async def turn_on(self, **kwargs: Any) -> None: ...

    @abstractmethod
    async def turn_off(self) -> None: ...

    @abstractmethod
    async def set_brightness(self, brightness: int) -> None: ...

    async def set_color(self, r: int, g: int, b: int) -> None:
        raise NotImplementedError("This light does not support color")

    async def set_color_temp(self, kelvin: int) -> None:
        raise NotImplementedError("This light does not support color temperature")

    async def execute_command(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        match action:
            case "turn_on":
                await self.turn_on(**params)
            case "turn_off":
                await self.turn_off()
            case "set_brightness":
                await self.set_brightness(params["brightness"])
            case "set_color":
                await self.set_color(params["r"], params["g"], params["b"])
            case "set_color_temp":
                await self.set_color_temp(params["kelvin"])
            case _:
                return {"error": f"Unknown action: {action}"}
        return {"status": "ok", "state": self._state.model_dump()}


class Thermostat(AbstractDevice):
    """ABC for thermostats (Ecobee, etc.)."""

    def __init__(self, device_id: str, name: str, plugin: str, room: str = "") -> None:
        super().__init__(device_id, name, DeviceType.THERMOSTAT, plugin, room)

    @abstractmethod
    async def set_temperature(self, target: float) -> None: ...

    @abstractmethod
    async def set_mode(self, mode: str) -> None: ...

    async def execute_command(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        match action:
            case "set_temperature":
                await self.set_temperature(params["target"])
            case "set_mode":
                await self.set_mode(params["mode"])
            case _:
                return {"error": f"Unknown action: {action}"}
        return {"status": "ok", "state": self._state.model_dump()}


class TV(AbstractDevice):
    """ABC for TVs (LG webOS, etc.)."""

    def __init__(self, device_id: str, name: str, plugin: str, room: str = "") -> None:
        super().__init__(device_id, name, DeviceType.TV, plugin, room)

    @abstractmethod
    async def turn_on(self) -> None: ...

    @abstractmethod
    async def turn_off(self) -> None: ...

    @abstractmethod
    async def set_volume(self, volume: int) -> None: ...

    @abstractmethod
    async def set_input(self, input_name: str) -> None: ...

    async def execute_command(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        match action:
            case "turn_on":
                await self.turn_on()
            case "turn_off":
                await self.turn_off()
            case "set_volume":
                await self.set_volume(params["volume"])
            case "set_input":
                await self.set_input(params["input"])
            case _:
                return {"error": f"Unknown action: {action}"}
        return {"status": "ok", "state": self._state.model_dump()}
