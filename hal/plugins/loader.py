"""Plugin discovery and loading."""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from hal.plugins.base import PluginBase
from hal.plugins.registry import PluginRegistry

if TYPE_CHECKING:
    from hal.core.context import AppContext

log = structlog.stdlib.get_logger()

# Map plugin names to their module paths
BUILTIN_PLUGINS: dict[str, str] = {
    "simulated": "hal.plugins_builtin.simulated.plugin",
    "hue": "hal.plugins_builtin.hue.plugin",
    "govee": "hal.plugins_builtin.govee.plugin",
    "lg_webos": "hal.plugins_builtin.lg_webos.plugin",
    "ecobee_ha": "hal.plugins_builtin.ecobee_ha.plugin",
}


async def load_plugins(ctx: AppContext) -> None:
    """Load and initialize all enabled plugins."""
    import importlib

    enabled = ctx.config.plugins.enabled
    log.info("plugins.loading", enabled=enabled)

    for name in enabled:
        module_path = BUILTIN_PLUGINS.get(name)
        if not module_path:
            log.warning("plugin.unknown", name=name)
            continue

        try:
            module = importlib.import_module(module_path)
            plugin_cls = getattr(module, "Plugin")
            plugin: PluginBase = plugin_cls(ctx)
            await plugin.setup()
            PluginRegistry.register(plugin)
            log.info("plugin.loaded", name=name)
        except Exception:
            log.error("plugin.load.failed", name=name, exc_info=True)
