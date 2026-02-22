"""Device-related Pydantic models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class DeviceType(str, Enum):
    LIGHT = "light"
    THERMOSTAT = "thermostat"
    TV = "tv"
    SWITCH = "switch"
    LOCK = "lock"
    SENSOR = "sensor"


class DeviceStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    UNKNOWN = "unknown"


class DeviceInfo(BaseModel):
    device_id: str
    name: str
    device_type: DeviceType
    plugin: str
    room: str = ""
    status: DeviceStatus = DeviceStatus.ONLINE
    capabilities: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DeviceState(BaseModel):
    device_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    is_on: bool = False
    brightness: int | None = None  # 0-100
    color_temp: int | None = None  # Kelvin
    rgb: tuple[int, int, int] | None = None
    temperature: float | None = None  # Current temp (thermostat/sensor)
    target_temperature: float | None = None
    volume: int | None = None  # 0-100
    input_source: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class DeviceCommand(BaseModel):
    device_id: str
    action: str  # turn_on, turn_off, set_brightness, set_color, etc.
    params: dict[str, Any] = Field(default_factory=dict)
