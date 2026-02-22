"""Command pattern for device operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Command:
    """A device command with undo support."""

    device_id: str
    action: str
    params: dict[str, Any] = field(default_factory=dict)
    previous_state: dict[str, Any] | None = None

    @property
    def undo_action(self) -> str | None:
        """Return the inverse action if known."""
        inverses = {
            "turn_on": "turn_off",
            "turn_off": "turn_on",
        }
        return inverses.get(self.action)
