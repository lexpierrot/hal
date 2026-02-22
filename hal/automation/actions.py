"""Automation action execution."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

import structlog

from hal.models.automation import Action
from hal.models.device import DeviceCommand

if TYPE_CHECKING:
    from hal.core.context import AppContext

log = structlog.stdlib.get_logger()


async def execute_action(action: Action, ctx: AppContext) -> None:
    """Execute a single automation action."""
    match action.type:
        case "device_command":
            await _exec_device_command(action.config, ctx)
        case "delay":
            seconds = action.config.get("seconds", 1)
            log.debug("automation.action.delay", seconds=seconds)
            await asyncio.sleep(seconds)
        case "notify":
            await _exec_notify(action.config, ctx)
        case "scene":
            await _exec_scene(action.config, ctx)
        case _:
            log.warning("automation.action.unknown", type=action.type)


async def _exec_device_command(config: dict[str, Any], ctx: AppContext) -> None:
    """Execute a device command action."""
    registry = ctx.device_registry
    if not registry:
        return

    command = DeviceCommand(
        device_id=config.get("device_id", ""),
        action=config.get("action", ""),
        params=config.get("params", {}),
    )
    try:
        await registry.execute(command)
        log.info("automation.action.device_command", device_id=command.device_id, action=command.action)
    except Exception:
        log.error("automation.action.device_command.failed", exc_info=True)


async def _exec_notify(config: dict[str, Any], ctx: AppContext) -> None:
    """Send a notification (via TTS or MQTT)."""
    message = config.get("message", "")
    log.info("automation.action.notify", message=message)

    # Try TTS
    pipeline = ctx.get("voice_pipeline")
    if pipeline and hasattr(pipeline, "speak"):
        await pipeline.speak(message)
        return

    # Fallback: publish to MQTT
    if ctx.mqtt:
        await ctx.mqtt.publish("notifications", {"message": message})


async def _exec_scene(config: dict[str, Any], ctx: AppContext) -> None:
    """Execute a scene (multiple device commands)."""
    commands = config.get("commands", [])
    for cmd_config in commands:
        await _exec_device_command(cmd_config, ctx)
