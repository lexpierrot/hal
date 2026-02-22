"""Memory and conversation models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MemoryType(str, Enum):
    PREFERENCE = "preference"  # "I like lights at 40%"
    FACT = "fact"              # "The bedroom has 3 Hue lights"
    PATTERN = "pattern"        # "User usually dims lights at 10pm"
    CORRECTION = "correction"  # "My name is Alex, not Alice"


class Memory(BaseModel):
    memory_id: str
    type: MemoryType
    content: str
    context: str = ""
    importance: float = 0.5  # 0-1
    created_at: datetime = Field(default_factory=datetime.now)
    last_accessed: datetime = Field(default_factory=datetime.now)
    access_count: int = 0


class ConversationMessage(BaseModel):
    role: str  # user, assistant, system, tool
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ConversationSession(BaseModel):
    session_id: str
    messages: list[ConversationMessage] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=datetime.now)
    ended_at: datetime | None = None
