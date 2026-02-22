"""LG webOS TV device implementation using aiowebostv."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog

from hal.devices.types import TV
from hal.models.device import DeviceState, DeviceStatus

log = structlog.stdlib.get_logger()


class LgTv(TV):
    """LG webOS TV controlled via aiowebostv."""

    def __init__(self, client: Any, name: str, room: str = "") -> None:
        super().__init__(device_id="lg_tv", name=name, plugin="lg_webos", room=room)
        self._client = client
        self._state = DeviceState(
            device_id=self.device_id,
            is_on=True,
            volume=20,
            input_source="HDMI1",
        )

    @property
    def capabilities(self) -> list[str]:
        return ["on_off", "volume", "input", "apps"]

    async def turn_on(self) -> None:
        # webOS Wake-on-LAN handled separately; TV must be on to receive commands
        try:
            await self._client.power_on()
        except Exception:
            log.warning("lg.tv.power_on_failed", exc_info=True)
        self._state.is_on = True
        self._state.timestamp = datetime.now()
        log.info("lg.tv.on", device=self.name)

    async def turn_off(self) -> None:
        try:
            await self._client.power_off()
        except Exception:
            self._status = DeviceStatus.OFFLINE
            log.warning("lg.tv.power_off_failed", exc_info=True)
        self._state.is_on = False
        self._state.timestamp = datetime.now()
        log.info("lg.tv.off", device=self.name)

    async def set_volume(self, volume: int) -> None:
        try:
            await self._client.set_volume(max(0, min(100, volume)))
        except Exception:
            log.warning("lg.tv.volume_failed", exc_info=True)
            return
        self._state.volume = volume
        self._state.timestamp = datetime.now()
        log.info("lg.tv.volume", device=self.name, volume=volume)

    async def set_input(self, input_name: str) -> None:
        try:
            await self._client.set_input(input_name)
        except Exception:
            log.warning("lg.tv.input_failed", exc_info=True)
            return
        self._state.input_source = input_name
        self._state.timestamp = datetime.now()
        log.info("lg.tv.input", device=self.name, input=input_name)

    async def execute_command(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        match action:
            case "launch_app":
                try:
                    await self._client.launch_app(params["app_id"])
                    return {"status": "ok", "app": params["app_id"]}
                except Exception:
                    return {"error": f"Failed to launch app: {params.get('app_id')}"}
            case "mute":
                try:
                    await self._client.set_mute(params.get("muted", True))
                    return {"status": "ok"}
                except Exception:
                    return {"error": "Failed to mute"}
            case _:
                return await super().execute_command(action, params)

    async def refresh_state(self) -> DeviceState:
        try:
            vol = await self._client.get_volume()
            self._state.volume = vol.get("volume", self._state.volume)
            self._state.is_on = True
            self._status = DeviceStatus.ONLINE
        except Exception:
            self._status = DeviceStatus.OFFLINE
        self._state.timestamp = datetime.now()
        return self._state
