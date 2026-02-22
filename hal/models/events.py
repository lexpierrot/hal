"""Event models for the internal event system."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class EventType(str, Enum):
    # Voice pipeline
    WAKE_DETECTED = "wake_detected"
    STT_RESULT = "stt_result"
    TTS_START = "tts_start"
    TTS_DONE = "tts_done"

    # Pipeline state
    STATE_CHANGED = "pipeline_state_changed"

    # Device
    DEVICE_STATE_CHANGED = "device_state_changed"
    DEVICE_REGISTERED = "device_registered"
    DEVICE_OFFLINE = "device_offline"

    # Brain
    INTENT_ROUTED = "intent_routed"
    LLM_RESPONSE = "llm_response"
    TOOL_CALLED = "tool_called"

    # Automation
    AUTOMATION_TRIGGERED = "automation_triggered"

    # MQTT
    MQTT_MESSAGE = "mqtt_message"


class Event(BaseModel):
    type: EventType
    timestamp: datetime = Field(default_factory=datetime.now)
    data: dict[str, Any] = Field(default_factory=dict)
    source: str = ""
