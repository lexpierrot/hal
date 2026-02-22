"""Device registry — central store for all device instances."""

from __future__ import annotations

from typing import Any

import structlog

from hal.core.events import EventBus
from hal.devices.base import AbstractDevice
from hal.exceptions import DeviceError, DeviceOfflineError
from hal.models.device import DeviceCommand, DeviceInfo, DeviceState

log = structlog.stdlib.get_logger()


class DeviceRegistry:
    """Manages all registered devices and dispatches commands."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus
        self._devices: dict[str, AbstractDevice] = {}

    def register(self, device: AbstractDevice) -> None:
        """Register a device."""
        self._devices[device.device_id] = device
        log.info("device.registered", device_id=device.device_id, name=device.name)

    def unregister(self, device_id: str) -> None:
        """Unregister a device."""
        if device_id in self._devices:
            del self._devices[device_id]
            log.info("device.unregistered", device_id=device_id)

    def get(self, device_id: str) -> AbstractDevice | None:
        """Get a device by ID."""
        return self._devices.get(device_id)

    def get_by_name(self, name: str) -> AbstractDevice | None:
        """Fuzzy match a device by name (case-insensitive substring)."""
        name_lower = name.lower()
        for device in self._devices.values():
            if name_lower in device.name.lower():
                return device
        return None

    def list_devices(self) -> list[DeviceInfo]:
        """List all registered devices."""
        return [d.info for d in self._devices.values()]

    def list_states(self) -> list[DeviceState]:
        """List all device states."""
        return [d.state for d in self._devices.values()]

    async def execute(self, command: DeviceCommand) -> dict[str, Any]:
        """Execute a command on a device."""
        device = self._devices.get(command.device_id)
        if not device:
            # Try name match
            device = self.get_by_name(command.device_id)
        if not device:
            raise DeviceError(f"Device not found: {command.device_id}")

        if not device.is_online:
            raise DeviceOfflineError(f"Device offline: {device.name}")

        log.info(
            "device.command",
            device_id=device.device_id,
            action=command.action,
            params=command.params,
        )

        result = await device.execute_command(command.action, command.params)

        # Emit state change event
        await self._event_bus.emit(
            "device.state_changed",
            device_id=device.device_id,
            state=device.state.model_dump(),
        )

        return result

    async def shutdown(self) -> None:
        """Shutdown all devices."""
        for device in self._devices.values():
            try:
                await device.shutdown()
            except Exception:
                log.warning("device.shutdown.error", device_id=device.device_id, exc_info=True)
        self._devices.clear()
