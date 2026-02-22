"""Plugin registry — tracks loaded plugins."""

from __future__ import annotations

import structlog

from hal.plugins.base import PluginBase

log = structlog.stdlib.get_logger()


class PluginRegistry:
    """Registry for loaded plugins."""

    _plugins: dict[str, PluginBase] = {}

    @classmethod
    def register(cls, plugin: PluginBase) -> None:
        cls._plugins[plugin.name] = plugin
        log.info("plugin.registered", name=plugin.name)

    @classmethod
    def get(cls, name: str) -> PluginBase | None:
        return cls._plugins.get(name)

    @classmethod
    def all(cls) -> list[PluginBase]:
        return list(cls._plugins.values())

    @classmethod
    async def teardown_all(cls) -> None:
        for plugin in cls._plugins.values():
            try:
                await plugin.teardown()
            except Exception:
                log.error("plugin.teardown.error", name=plugin.name, exc_info=True)
        cls._plugins.clear()
