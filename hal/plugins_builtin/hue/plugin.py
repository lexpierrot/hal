"""Philips Hue plugin — bridge discovery + light control via aiohue V2 API."""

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
        self._bridge = None

    @property
    def name(self) -> str:
        return "hue"

    async def setup(self) -> None:
        try:
            from aiohue import HueBridgeV2
        except ImportError:
            log.error("hue.import_error", msg="aiohue not installed. pip install aiohue")
            return

        bridge_ip = os.getenv("HUE_BRIDGE_IP")
        username = os.getenv("HUE_USERNAME")
        if not bridge_ip or not username:
            log.warning("hue.config_missing", msg="Set HUE_BRIDGE_IP and HUE_USERNAME env vars")
            return

        try:
            self._bridge = HueBridgeV2(bridge_ip, username)
            await self._bridge.initialize()
            log.info("hue.connected", bridge_ip=bridge_ip)

            # Register discovered lights
            from hal.plugins_builtin.hue.devices import HueLight

            registry = self.ctx.device_registry
            if not registry:
                return

            for light in self._bridge.lights:
                device = HueLight(
                    bridge=self._bridge,
                    hue_light=light,
                    room=self._get_room(light),
                )
                registry.register(device)
                log.info("hue.light.registered", name=light.metadata.name, id=light.id)

        except Exception:
            log.error("hue.connection_failed", bridge_ip=bridge_ip, exc_info=True)

    def _get_room(self, light: object) -> str:
        """Try to get room name from Hue groups."""
        try:
            if self._bridge:
                for room in self._bridge.groups:
                    if hasattr(room, "services"):
                        for svc in room.services:
                            if hasattr(svc, "rid") and svc.rid == light.id:
                                return room.metadata.name
        except Exception:
            pass
        return ""

    async def teardown(self) -> None:
        if self._bridge:
            await self._bridge.close()
            log.info("hue.disconnected")
