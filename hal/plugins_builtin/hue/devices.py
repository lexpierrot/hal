"""Philips Hue light device implementation using aiohue V2."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog

from hal.devices.types import Light
from hal.models.device import DeviceState

log = structlog.stdlib.get_logger()


class HueLight(Light):
    """Philips Hue light controlled via aiohue V2 API."""

    def __init__(self, bridge: Any, hue_light: Any, room: str = "") -> None:
        name = hue_light.metadata.name if hasattr(hue_light.metadata, "name") else str(hue_light.id)
        super().__init__(
            device_id=f"hue_{hue_light.id}",
            name=name,
            plugin="hue",
            room=room,
        )
        self._bridge = bridge
        self._hue_light = hue_light
        self._sync_state()

    def _sync_state(self) -> None:
        """Sync state from the Hue light object."""
        light = self._hue_light
        self._state = DeviceState(
            device_id=self.device_id,
            is_on=light.on.on if hasattr(light, "on") else False,
            brightness=self._hue_to_pct(light.dimming.brightness) if hasattr(light, "dimming") and light.dimming else None,
            color_temp=self._mirek_to_kelvin(light.color_temperature.mirek) if hasattr(light, "color_temperature") and light.color_temperature and light.color_temperature.mirek else None,
            timestamp=datetime.now(),
        )

    @property
    def capabilities(self) -> list[str]:
        caps = ["on_off"]
        if hasattr(self._hue_light, "dimming") and self._hue_light.dimming:
            caps.append("brightness")
        if hasattr(self._hue_light, "color") and self._hue_light.color:
            caps.append("color")
        if hasattr(self._hue_light, "color_temperature") and self._hue_light.color_temperature:
            caps.append("color_temp")
        return caps

    async def turn_on(self, **kwargs: Any) -> None:
        from aiohue.v2.models.light import LightPut
        update = LightPut(on={"on": True})
        if "brightness" in kwargs:
            update.dimming = {"brightness": self._pct_to_hue(kwargs["brightness"])}
        await self._bridge.lights.update(self._hue_light.id, update)
        self._state.is_on = True
        self._state.timestamp = datetime.now()
        log.info("hue.light.on", device=self.name)

    async def turn_off(self) -> None:
        from aiohue.v2.models.light import LightPut
        update = LightPut(on={"on": False})
        await self._bridge.lights.update(self._hue_light.id, update)
        self._state.is_on = False
        self._state.timestamp = datetime.now()
        log.info("hue.light.off", device=self.name)

    async def set_brightness(self, brightness: int) -> None:
        from aiohue.v2.models.light import LightPut
        hue_bri = self._pct_to_hue(brightness)
        update = LightPut(dimming={"brightness": hue_bri})
        if brightness > 0:
            update.on = {"on": True}
        await self._bridge.lights.update(self._hue_light.id, update)
        self._state.brightness = brightness
        self._state.is_on = brightness > 0
        self._state.timestamp = datetime.now()
        log.info("hue.light.brightness", device=self.name, brightness=brightness)

    async def set_color(self, r: int, g: int, b: int) -> None:
        from aiohue.v2.models.light import LightPut
        xy = self._rgb_to_xy(r, g, b)
        update = LightPut(color={"xy": {"x": xy[0], "y": xy[1]}})
        await self._bridge.lights.update(self._hue_light.id, update)
        self._state.rgb = (r, g, b)
        self._state.timestamp = datetime.now()
        log.info("hue.light.color", device=self.name, rgb=(r, g, b))

    async def set_color_temp(self, kelvin: int) -> None:
        from aiohue.v2.models.light import LightPut
        mirek = self._kelvin_to_mirek(kelvin)
        update = LightPut(color_temperature={"mirek": mirek})
        await self._bridge.lights.update(self._hue_light.id, update)
        self._state.color_temp = kelvin
        self._state.timestamp = datetime.now()
        log.info("hue.light.color_temp", device=self.name, kelvin=kelvin)

    async def refresh_state(self) -> DeviceState:
        self._sync_state()
        return self._state

    @staticmethod
    def _pct_to_hue(pct: int) -> float:
        """Convert 0-100 percentage to Hue 0-100 brightness."""
        return max(0.0, min(100.0, float(pct)))

    @staticmethod
    def _hue_to_pct(hue_bri: float) -> int:
        return max(0, min(100, int(hue_bri)))

    @staticmethod
    def _kelvin_to_mirek(kelvin: int) -> int:
        return max(153, min(500, int(1_000_000 / kelvin)))

    @staticmethod
    def _mirek_to_kelvin(mirek: int) -> int:
        return int(1_000_000 / mirek) if mirek else 4000

    @staticmethod
    def _rgb_to_xy(r: int, g: int, b: int) -> tuple[float, float]:
        """Convert RGB to CIE xy color space (simplified)."""
        r_norm = r / 255.0
        g_norm = g / 255.0
        b_norm = b / 255.0

        # Apply gamma correction
        r_norm = ((r_norm + 0.055) / 1.055) ** 2.4 if r_norm > 0.04045 else r_norm / 12.92
        g_norm = ((g_norm + 0.055) / 1.055) ** 2.4 if g_norm > 0.04045 else g_norm / 12.92
        b_norm = ((b_norm + 0.055) / 1.055) ** 2.4 if b_norm > 0.04045 else b_norm / 12.92

        x = r_norm * 0.4124 + g_norm * 0.3576 + b_norm * 0.1805
        y = r_norm * 0.2126 + g_norm * 0.7152 + b_norm * 0.0722
        z = r_norm * 0.0193 + g_norm * 0.1192 + b_norm * 0.9505

        total = x + y + z
        if total == 0:
            return (0.3127, 0.3290)  # D65 white point
        return (x / total, y / total)
