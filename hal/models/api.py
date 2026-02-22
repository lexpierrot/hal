"""API request/response models."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from hal.models.device import DeviceInfo, DeviceState


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)


class DeviceListResponse(BaseModel):
    devices: list[DeviceInfo]


class DeviceStateResponse(BaseModel):
    states: list[DeviceState]


class DeviceCommandRequest(BaseModel):
    device_id: str
    action: str
    params: dict[str, Any] = Field(default_factory=dict)


class DeviceCommandResponse(BaseModel):
    success: bool
    result: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class AutomationCreateRequest(BaseModel):
    name: str
    description: str = ""
    triggers: list[dict[str, Any]]
    conditions: list[dict[str, Any]] = Field(default_factory=list)
    actions: list[dict[str, Any]]


class StatusResponse(BaseModel):
    name: str
    version: str
    voice_enabled: bool
    mqtt_connected: bool
    device_count: int
    automation_count: int


class WebSocketMessage(BaseModel):
    type: str  # state_update, chat, voice_state, device_state
    data: dict[str, Any] = Field(default_factory=dict)
