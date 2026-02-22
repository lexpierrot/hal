"""Tool definitions for LLM function calling.

Provides shared tool schemas in both Ollama (OpenAI-compatible) and
Anthropic tool-use formats so either engine can invoke the same set of
home-automation tools.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Canonical tool definitions — engine-agnostic
# ---------------------------------------------------------------------------
# Each entry is a dict with:
#   name, description, parameters (JSON Schema object)

_TOOL_DEFINITIONS: list[dict] = [
    {
        "name": "control_device",
        "description": (
            "Control a smart-home device. Use this to turn devices on/off, "
            "set brightness, change color temperature, adjust thermostat "
            "target temperature, change TV input, set volume, etc."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "Device ID or human-readable device name.",
                },
                "action": {
                    "type": "string",
                    "description": (
                        "The action to perform. One of: turn_on, turn_off, "
                        "set_brightness, set_color_temp, set_rgb, "
                        "set_temperature, set_volume, set_input."
                    ),
                },
                "params": {
                    "type": "object",
                    "description": (
                        "Action-specific parameters, e.g. "
                        '{"brightness": 80}, {"target_temperature": 72}, '
                        '{"input_source": "HDMI1"}.'
                    ),
                    "additionalProperties": True,
                },
            },
            "required": ["device_id", "action"],
        },
    },
    {
        "name": "list_devices",
        "description": (
            "List all registered smart-home devices with their type, room, "
            "status, and capabilities."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "get_device_state",
        "description": (
            "Get the current state of all devices (on/off, brightness, "
            "temperature, volume, etc.)."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "create_automation",
        "description": (
            "Create a new automation rule. Automations trigger actions "
            "when a condition is met (e.g. time of day, device state change, "
            "sensor reading threshold)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Human-readable name for the automation.",
                },
                "trigger": {
                    "type": "object",
                    "description": (
                        'Trigger definition, e.g. {"type": "time", "at": "22:00"} '
                        'or {"type": "state", "device_id": "lamp_1", "state": "off"}.'
                    ),
                    "additionalProperties": True,
                },
                "actions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": True,
                    },
                    "description": (
                        "List of actions to execute when triggered, e.g. "
                        '[{"device_id": "lamp_1", "action": "turn_off"}].'
                    ),
                },
            },
            "required": ["name", "trigger", "actions"],
        },
    },
    {
        "name": "get_time",
        "description": "Get the current date and time.",
        "parameters": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "set_reminder",
        "description": (
            "Set a reminder that will be announced at a future time."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "The reminder message to announce.",
                },
                "time": {
                    "type": "string",
                    "description": (
                        "ISO-8601 datetime or natural-language time "
                        '(e.g. "2025-06-01T18:00:00", "in 30 minutes", "tomorrow at 8am").'
                    ),
                },
            },
            "required": ["message", "time"],
        },
    },
    {
        "name": "search_memory",
        "description": (
            "Search HAL's long-term memory for past conversations, user "
            "preferences, or learned facts."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Natural-language search query.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return (default 5).",
                },
            },
            "required": ["query"],
        },
    },
]


# ---------------------------------------------------------------------------
# Ollama format  (OpenAI-compatible function calling)
# ---------------------------------------------------------------------------

def get_tools_for_ollama() -> list[dict]:
    """Return tool definitions in Ollama / OpenAI function-calling format.

    Each entry looks like::

        {
            "type": "function",
            "function": {
                "name": "...",
                "description": "...",
                "parameters": { ... JSON Schema ... }
            }
        }
    """
    tools: list[dict] = []
    for defn in _TOOL_DEFINITIONS:
        tools.append(
            {
                "type": "function",
                "function": {
                    "name": defn["name"],
                    "description": defn["description"],
                    "parameters": defn["parameters"],
                },
            }
        )
    return tools


# ---------------------------------------------------------------------------
# Anthropic / Claude format
# ---------------------------------------------------------------------------

def get_tools_for_claude() -> list[dict]:
    """Return tool definitions in the Anthropic tool-use format.

    Each entry looks like::

        {
            "name": "...",
            "description": "...",
            "input_schema": { ... JSON Schema ... }
        }
    """
    tools: list[dict] = []
    for defn in _TOOL_DEFINITIONS:
        tools.append(
            {
                "name": defn["name"],
                "description": defn["description"],
                "input_schema": defn["parameters"],
            }
        )
    return tools
