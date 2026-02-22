"""Automation rule models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TriggerType(str, Enum):
    TIME = "time"
    STATE = "state"
    EVENT = "event"
    SUNRISE = "sunrise"
    SUNSET = "sunset"


class Trigger(BaseModel):
    type: TriggerType
    config: dict[str, Any] = Field(default_factory=dict)
    # TIME: {"cron": "0 22 * * *"}
    # STATE: {"device_id": "...", "attribute": "is_on", "from": false, "to": true}
    # EVENT: {"event_type": "..."}


class Condition(BaseModel):
    type: str  # "state", "time_range", "and", "or"
    config: dict[str, Any] = Field(default_factory=dict)


class Action(BaseModel):
    type: str  # "device_command", "delay", "notify", "scene"
    config: dict[str, Any] = Field(default_factory=dict)
    # device_command: {"device_id": "...", "action": "turn_on", "params": {...}}
    # delay: {"seconds": 5}
    # notify: {"message": "..."}


class AutomationRule(BaseModel):
    rule_id: str
    name: str
    description: str = ""
    enabled: bool = True
    triggers: list[Trigger] = Field(default_factory=list)
    conditions: list[Condition] = Field(default_factory=list)
    actions: list[Action] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    last_triggered: datetime | None = None
