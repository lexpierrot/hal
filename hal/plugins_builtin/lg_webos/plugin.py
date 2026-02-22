"""LG webOS TV plugin — discovery, pairing, and control via aiowebostv."""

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
        self._client = None

    @property
    def name(self) -> str:
        return "lg_webos"

    async def setup(self) -> None:
        try:
            from aiowebostv import WebOsClient
        except ImportError:
            log.error("lg_webos.import_error", msg="aiowebostv not installed. pip install aiowebostv")
            return

        tv_ip = os.getenv("LG_TV_IP")
        if not tv_ip:
            log.warning("lg_webos.config_missing", msg="Set LG_TV_IP env var")
            return

        try:
            client = WebOsClient(tv_ip)
            await client.connect()
            self._client = client
            log.info("lg_webos.connected", tv_ip=tv_ip)

            from hal.plugins_builtin.lg_webos.devices import LgTv

            registry = self.ctx.device_registry
            if not registry:
                return

            device = LgTv(client=client, name="LG TV", room="Living Room")
            registry.register(device)
            log.info("lg_webos.tv.registered", name="LG TV")

        except Exception:
            log.error("lg_webos.connection_failed", tv_ip=tv_ip, exc_info=True)

    async def teardown(self) -> None:
        if self._client:
            await self._client.disconnect()
            log.info("lg_webos.disconnected")
