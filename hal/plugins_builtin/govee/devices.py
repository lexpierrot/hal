"""Govee light device implementation using UDP LAN control."""

from __future__ import annotations

import asyncio
import json
import socket
from datetime import datetime
from typing import Any

import structlog

from hal.devices.types import Light
from hal.models.device import DeviceState

log = structlog.stdlib.get_logger()

GOVEE_PORT = 4003


class GoveeLight(Light):
    """Govee light controlled via UDP LAN protocol."""

    def __init__(self, ip: str, name: str, room: str = "") -> None:
        device_id = f"govee_{ip.replace('.', '_')}"
        super().__init__(device_id=device_id, name=name, plugin="govee", room=room)
        self._ip = ip
        self._state = DeviceState(device_id=device_id, is_on=False, brightness=100)

    @property
    def capabilities(self) -> list[str]:
        return ["on_off", "brightness", "color"]

    async def turn_on(self, **kwargs: Any) -> None:
        await self._send_command({"msg": {"cmd": "turn", "data": {"value": 1}}})
        self._state.is_on = True
        self._state.timestamp = datetime.now()
        if "brightness" in kwargs:
            await self.set_brightness(kwargs["brightness"])
        log.info("govee.light.on", device=self.name)

    async def turn_off(self) -> None:
        await self._send_command({"msg": {"cmd": "turn", "data": {"value": 0}}})
        self._state.is_on = False
        self._state.timestamp = datetime.now()
        log.info("govee.light.off", device=self.name)

    async def set_brightness(self, brightness: int) -> None:
        value = max(0, min(100, brightness))
        await self._send_command({"msg": {"cmd": "brightness", "data": {"value": value}}})
        self._state.brightness = value
        self._state.is_on = value > 0
        self._state.timestamp = datetime.now()
        log.info("govee.light.brightness", device=self.name, brightness=value)

    async def set_color(self, r: int, g: int, b: int) -> None:
        await self._send_command({
            "msg": {
                "cmd": "colorwc",
                "data": {
                    "color": {"r": r, "g": g, "b": b},
                    "colorTemInKelvin": 0,
                },
            }
        })
        self._state.rgb = (r, g, b)
        self._state.timestamp = datetime.now()
        log.info("govee.light.color", device=self.name, rgb=(r, g, b))

    async def _send_command(self, command: dict[str, Any]) -> None:
        """Send a UDP command to the Govee device."""
        loop = asyncio.get_event_loop()
        data = json.dumps(command).encode()
        try:
            await loop.run_in_executor(None, self._send_udp, data)
        except Exception:
            log.warning("govee.send_failed", device=self.name, ip=self._ip, exc_info=True)

    def _send_udp(self, data: bytes) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(1.0)
        try:
            sock.sendto(data, (self._ip, GOVEE_PORT))
        finally:
            sock.close()
