"""Plugin base class — all plugins must implement this interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from hal.core.context import AppContext


class PluginBase(ABC):
    """Abstract base for device plugins."""

    def __init__(self, ctx: AppContext) -> None:
        self.ctx = ctx

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique plugin name (e.g., 'hue', 'govee')."""
        ...

    @abstractmethod
    async def setup(self) -> None:
        """Initialize plugin, discover devices, register them."""
        ...

    @abstractmethod
    async def teardown(self) -> None:
        """Clean up plugin resources."""
        ...
