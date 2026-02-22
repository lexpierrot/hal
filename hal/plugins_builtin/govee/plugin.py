"""Govee LAN plugin — UDP discovery and control."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import structlog

from hal.plugins.base import PluginBase

if TYPE_CHECKING:
    from hal.core.context import AppContext

log = structlog.stdlib.get_logger()


class Plugin(PluginBase):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__(ctx)
        self._devices_config: list[dict[str, str]] = []

    @property
    def name(self) -> str:
        return "govee"

    async def setup(self) -> None:
        # Parse GOVEE_DEVICES env: "ip1:name1:room1,ip2:name2:room2"
        raw = os.getenv("GOVEE_DEVICES", "")
        if not raw:
            log.info("govee.no_devices", msg="Set GOVEE_DEVICES env var (ip:name:room,...)")
            return

        from hal.plugins_builtin.govee.devices import GoveeLight

        registry = self.ctx.device_registry
        if not registry:
            return

        for entry in raw.split(","):
            parts = entry.strip().split(":")
            if len(parts) < 2:
                continue
            ip = parts[0].strip()
            name = parts[1].strip()
            room = parts[2].strip() if len(parts) > 2 else ""

            device = GoveeLight(ip=ip, name=name, room=room)
            registry.register(device)
            log.info("govee.light.registered", name=name, ip=ip)

    async def teardown(self) -> None:
        log.info("govee.teardown")
