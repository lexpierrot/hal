"""Ecobee via Home Assistant REST API bridge plugin."""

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
        self._ha_url: str = ""
        self._ha_token: str = ""

    @property
    def name(self) -> str:
        return "ecobee_ha"

    async def setup(self) -> None:
        self._ha_url = os.getenv("HA_URL", "").rstrip("/")
        self._ha_token = os.getenv("HA_TOKEN", "")

        if not self._ha_url or not self._ha_token:
            log.warning("ecobee_ha.config_missing", msg="Set HA_URL and HA_TOKEN env vars")
            return

        try:
            import httpx

            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    f"{self._ha_url}/api/states",
                    headers={"Authorization": f"Bearer {self._ha_token}"},
                    timeout=10,
                )
                resp.raise_for_status()
                entities = resp.json()

            # Find Ecobee climate entities
            from hal.plugins_builtin.ecobee_ha.devices import EcobeeThermostat

            registry = self.ctx.device_registry
            if not registry:
                return

            for entity in entities:
                entity_id: str = entity.get("entity_id", "")
                if entity_id.startswith("climate.") and "ecobee" in entity_id.lower():
                    name = entity.get("attributes", {}).get("friendly_name", entity_id)
                    device = EcobeeThermostat(
                        entity_id=entity_id,
                        name=name,
                        ha_url=self._ha_url,
                        ha_token=self._ha_token,
                        initial_state=entity,
                    )
                    registry.register(device)
                    log.info("ecobee_ha.registered", entity_id=entity_id, name=name)

        except Exception:
            log.error("ecobee_ha.setup_failed", exc_info=True)

    async def teardown(self) -> None:
        log.info("ecobee_ha.teardown")
