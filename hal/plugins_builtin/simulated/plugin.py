"""Simulated device plugin for testing without real hardware."""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from hal.plugins.base import PluginBase
from hal.plugins_builtin.simulated.devices import (
    SimulatedLight,
    SimulatedThermostat,
    SimulatedTV,
)

if TYPE_CHECKING:
    from hal.core.context import AppContext

log = structlog.stdlib.get_logger()

# Default simulated devices
DEFAULT_DEVICES = [
    {"type": "light", "id": "sim_light_living", "name": "Living Room Light", "room": "Living Room"},
    {"type": "light", "id": "sim_light_bedroom", "name": "Bedroom Light", "room": "Bedroom"},
    {"type": "light", "id": "sim_light_kitchen", "name": "Kitchen Light", "room": "Kitchen"},
    {"type": "thermostat", "id": "sim_thermostat", "name": "Thermostat", "room": "Hallway"},
    {"type": "tv", "id": "sim_tv_living", "name": "Living Room TV", "room": "Living Room"},
]


class Plugin(PluginBase):
    @property
    def name(self) -> str:
        return "simulated"

    async def setup(self) -> None:
        registry = self.ctx.device_registry
        if not registry:
            return

        for dev in DEFAULT_DEVICES:
            match dev["type"]:
                case "light":
                    device = SimulatedLight(dev["id"], dev["name"], dev.get("room", ""))
                case "thermostat":
                    device = SimulatedThermostat(dev["id"], dev["name"], dev.get("room", ""))
                case "tv":
                    device = SimulatedTV(dev["id"], dev["name"], dev.get("room", ""))
                case _:
                    continue
            registry.register(device)

        log.info("simulated.setup", device_count=len(DEFAULT_DEVICES))

    async def teardown(self) -> None:
        log.info("simulated.teardown")
