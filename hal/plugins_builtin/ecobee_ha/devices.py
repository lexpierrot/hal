"""Ecobee thermostat via Home Assistant REST API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog

from hal.devices.types import Thermostat
from hal.models.device import DeviceState, DeviceStatus

log = structlog.stdlib.get_logger()


class EcobeeThermostat(Thermostat):
    """Ecobee thermostat controlled via Home Assistant REST API bridge."""

    def __init__(
        self,
        entity_id: str,
        name: str,
        ha_url: str,
        ha_token: str,
        initial_state: dict[str, Any] | None = None,
    ) -> None:
        device_id = f"ecobee_{entity_id.replace('.', '_')}"
        super().__init__(device_id=device_id, name=name, plugin="ecobee_ha")
        self._entity_id = entity_id
        self._ha_url = ha_url
        self._ha_token = ha_token
        self._parse_ha_state(initial_state or {})

    @property
    def capabilities(self) -> list[str]:
        return ["temperature", "mode", "humidity"]

    def _parse_ha_state(self, entity: dict[str, Any]) -> None:
        attrs = entity.get("attributes", {})
        self._state = DeviceState(
            device_id=self.device_id,
            is_on=entity.get("state") != "off",
            temperature=attrs.get("current_temperature"),
            target_temperature=attrs.get("temperature"),
            extra={
                "mode": entity.get("state", "auto"),
                "humidity": attrs.get("current_humidity"),
                "hvac_action": attrs.get("hvac_action"),
            },
            timestamp=datetime.now(),
        )

    async def _call_ha_service(self, domain: str, service: str, data: dict[str, Any]) -> None:
        import httpx

        url = f"{self._ha_url}/api/services/{domain}/{service}"
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                url,
                json={"entity_id": self._entity_id, **data},
                headers={"Authorization": f"Bearer {self._ha_token}"},
                timeout=10,
            )
            resp.raise_for_status()

    async def set_temperature(self, target: float) -> None:
        try:
            await self._call_ha_service("climate", "set_temperature", {"temperature": target})
            self._state.target_temperature = target
            self._state.timestamp = datetime.now()
            log.info("ecobee.temp.set", device=self.name, target=target)
        except Exception:
            self._status = DeviceStatus.OFFLINE
            log.error("ecobee.temp.failed", exc_info=True)
            raise

    async def set_mode(self, mode: str) -> None:
        try:
            await self._call_ha_service("climate", "set_hvac_mode", {"hvac_mode": mode})
            self._state.extra["mode"] = mode
            self._state.timestamp = datetime.now()
            log.info("ecobee.mode.set", device=self.name, mode=mode)
        except Exception:
            self._status = DeviceStatus.OFFLINE
            log.error("ecobee.mode.failed", exc_info=True)
            raise

    async def refresh_state(self) -> DeviceState:
        try:
            import httpx

            url = f"{self._ha_url}/api/states/{self._entity_id}"
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {self._ha_token}"},
                    timeout=10,
                )
                resp.raise_for_status()
                self._parse_ha_state(resp.json())
                self._status = DeviceStatus.ONLINE
        except Exception:
            self._status = DeviceStatus.OFFLINE
            log.warning("ecobee.refresh.failed", exc_info=True)
        return self._state
