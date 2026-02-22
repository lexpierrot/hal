"""Abstract base class for all HAL devices."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from hal.models.device import DeviceInfo, DeviceState, DeviceStatus, DeviceType


class AbstractDevice(ABC):
    """Base interface that all device implementations must satisfy."""

    def __init__(
        self,
        device_id: str,
        name: str,
        device_type: DeviceType,
        plugin: str,
        room: str = "",
    ) -> None:
        self._device_id = device_id
        self._name = name
        self._device_type = device_type
        self._plugin = plugin
        self._room = room
        self._status = DeviceStatus.ONLINE
        self._state = DeviceState(device_id=device_id)

    @property
    def device_id(self) -> str:
        return self._device_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def device_type(self) -> DeviceType:
        return self._device_type

    @property
    def is_online(self) -> bool:
        return self._status == DeviceStatus.ONLINE

    @property
    def info(self) -> DeviceInfo:
        return DeviceInfo(
            device_id=self._device_id,
            name=self._name,
            device_type=self._device_type,
            plugin=self._plugin,
            room=self._room,
            status=self._status,
            capabilities=self.capabilities,
        )

    @property
    def state(self) -> DeviceState:
        return self._state

    @property
    @abstractmethod
    def capabilities(self) -> list[str]:
        """List of supported capabilities (e.g., 'brightness', 'color', 'temperature')."""
        ...

    @abstractmethod
    async def execute_command(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        """Execute a command and return result dict."""
        ...

    async def refresh_state(self) -> DeviceState:
        """Refresh and return current state from hardware. Default: return cached state."""
        return self._state

    async def shutdown(self) -> None:
        """Clean up resources. Override if needed."""
        pass
