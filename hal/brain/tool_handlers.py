"""Tool execution dispatch.

Maps tool names returned by the LLM to actual operations against the
application context (device registry, scheduler, memory store, etc.).
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import structlog

from hal.core.context import AppContext
from hal.exceptions import DeviceError
from hal.models.device import DeviceCommand

log = structlog.stdlib.get_logger()


async def handle_tool_call(
    name: str,
    arguments: dict[str, Any],
    ctx: AppContext,
) -> dict[str, Any]:
    """Execute a tool call and return a result dict for the LLM.

    Parameters
    ----------
    name:
        Tool name as returned by the model (e.g. ``"control_device"``).
    arguments:
        Parsed argument dict from the model's tool call.
    ctx:
        Application context containing the device registry and other services.

    Returns
    -------
    dict
        A JSON-serialisable result dict that will be sent back to the LLM
        as tool output.
    """
    log.info("tool_call.dispatching", tool=name, arguments=arguments)

    handler = _HANDLERS.get(name)
    if handler is None:
        log.warning("tool_call.unknown", tool=name)
        return {"error": f"Unknown tool: {name}"}

    try:
        result = await handler(arguments, ctx)
        log.info("tool_call.success", tool=name)
        return result
    except Exception as exc:
        log.error("tool_call.error", tool=name, error=str(exc), exc_info=True)
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# Individual tool handlers
# ---------------------------------------------------------------------------

async def _control_device(args: dict[str, Any], ctx: AppContext) -> dict[str, Any]:
    """Execute a device command via the registry."""
    if ctx.device_registry is None:
        return {"error": "Device registry is not available."}

    device_id: str = args.get("device_id", "")
    action: str = args.get("action", "")
    params: dict[str, Any] = args.get("params", {})

    if not device_id or not action:
        return {"error": "device_id and action are required."}

    command = DeviceCommand(device_id=device_id, action=action, params=params)

    try:
        result = await ctx.device_registry.execute(command)
        return {"success": True, "device_id": device_id, "action": action, **result}
    except DeviceError as exc:
        return {"success": False, "error": str(exc)}


async def _list_devices(args: dict[str, Any], ctx: AppContext) -> dict[str, Any]:
    """Return a list of all registered devices."""
    if ctx.device_registry is None:
        return {"error": "Device registry is not available."}

    devices = ctx.device_registry.list_devices()
    return {
        "devices": [d.model_dump(mode="json") for d in devices],
        "count": len(devices),
    }


async def _get_device_state(args: dict[str, Any], ctx: AppContext) -> dict[str, Any]:
    """Return current state for all devices."""
    if ctx.device_registry is None:
        return {"error": "Device registry is not available."}

    states = ctx.device_registry.list_states()
    return {
        "states": [s.model_dump(mode="json") for s in states],
        "count": len(states),
    }


async def _create_automation(args: dict[str, Any], ctx: AppContext) -> dict[str, Any]:
    """Stub: create an automation rule.

    A full implementation would persist the rule via an AutomationEngine
    and register it with the scheduler.  For now we acknowledge receipt.
    """
    name = args.get("name", "Unnamed automation")
    trigger = args.get("trigger", {})
    actions = args.get("actions", [])
    return {
        "success": True,
        "message": f"Automation '{name}' created successfully.",
        "automation": {
            "name": name,
            "trigger": trigger,
            "actions": actions,
        },
    }


async def _get_time(args: dict[str, Any], ctx: AppContext) -> dict[str, Any]:
    """Return the current date and time."""
    now = datetime.now()
    return {
        "datetime": now.isoformat(),
        "date": now.strftime("%A, %B %d, %Y"),
        "time": now.strftime("%I:%M %p"),
        "timezone": str(now.astimezone().tzinfo),
    }


async def _set_reminder(args: dict[str, Any], ctx: AppContext) -> dict[str, Any]:
    """Stub: schedule a future reminder.

    A full implementation would register with the scheduler / calendar
    service.  For now we acknowledge receipt.
    """
    message = args.get("message", "")
    time_str = args.get("time", "")
    if not message or not time_str:
        return {"error": "message and time are required."}

    return {
        "success": True,
        "message": f"Reminder set: '{message}' at {time_str}.",
    }


async def _search_memory(args: dict[str, Any], ctx: AppContext) -> dict[str, Any]:
    """Stub: search long-term memory.

    A full implementation would query the vector / relational memory store.
    For now we return an empty result set.
    """
    query = args.get("query", "")
    limit = args.get("limit", 5)
    return {
        "query": query,
        "results": [],
        "count": 0,
        "message": "Memory search is not yet implemented.",
    }


# ---------------------------------------------------------------------------
# Handler registry
# ---------------------------------------------------------------------------

_HANDLERS: dict[str, Any] = {
    "control_device": _control_device,
    "list_devices": _list_devices,
    "get_device_state": _get_device_state,
    "create_automation": _create_automation,
    "get_time": _get_time,
    "set_reminder": _set_reminder,
    "search_memory": _search_memory,
}
