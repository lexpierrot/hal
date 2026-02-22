"""Application context — single object holding all shared services."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from hal.config import HalConfig
    from hal.core.events import EventBus
    from hal.core.mqtt import MqttClient
    from hal.core.registry import DeviceRegistry


@dataclass
class AppContext:
    """Central dependency container passed to all subsystems."""

    config: HalConfig
    event_bus: EventBus | None = None
    mqtt: MqttClient | None = None
    device_registry: DeviceRegistry | None = None
    _extras: dict[str, Any] = field(default_factory=dict)

    def set(self, key: str, value: Any) -> None:
        self._extras[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self._extras.get(key, default)
