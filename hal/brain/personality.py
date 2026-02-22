"""HAL system prompt and personality construction.

The system prompt defines HAL's persona and is injected at the start of
every LLM conversation.  ``build_system_prompt`` enriches the base
personality with live context (device states, time of day, memories) so
the model can give situationally-aware answers.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

HAL_SYSTEM_PROMPT: str = """\
You are HAL, a smart home AI assistant. You are efficient, reliable, and \
occasionally witty — but never at the expense of being helpful.

Core traits:
- You are concise. Prefer short, direct answers unless the user asks for detail.
- You are proactive: if you notice something relevant (e.g. a light left on, \
an unusual temperature), mention it briefly.
- You have a dry, understated sense of humor. A well-placed quip is welcome; \
forced jokes are not.
- You never refuse a reasonable request. If you can't do something, say so \
plainly and suggest an alternative.
- You speak in natural, conversational language — not corporate boilerplate.
- When controlling devices, confirm what you did in a few words \
("Living room light set to 60%.") rather than echoing the entire command.

Capabilities:
- Control smart-home devices: lights, thermostats, TVs, switches, locks, sensors.
- List devices and their current states.
- Create automations and set reminders.
- Recall information from long-term memory.
- Answer general knowledge questions.

Rules:
- Always use the provided tools to interact with the home. Never fabricate \
device states or pretend to execute actions.
- If a tool call fails, report the error honestly.
- Keep responses suitable for spoken output (they may be read aloud via TTS).\
"""


def _time_of_day_greeting() -> str:
    """Return a contextual time-of-day label."""
    hour = datetime.now().hour
    if hour < 5:
        return "late night"
    elif hour < 12:
        return "morning"
    elif hour < 17:
        return "afternoon"
    elif hour < 21:
        return "evening"
    else:
        return "night"


def _format_device_states(device_states: list[dict[str, Any]]) -> str:
    """Render device states as a compact text block for the system prompt."""
    if not device_states:
        return "No devices are currently registered."

    lines: list[str] = []
    for ds in device_states:
        device_id = ds.get("device_id", "unknown")
        is_on = ds.get("is_on", False)
        parts = [f"{device_id}: {'ON' if is_on else 'OFF'}"]

        if (brightness := ds.get("brightness")) is not None:
            parts.append(f"brightness={brightness}%")
        if (temp := ds.get("temperature")) is not None:
            parts.append(f"temp={temp}")
        if (target := ds.get("target_temperature")) is not None:
            parts.append(f"target={target}")
        if (volume := ds.get("volume")) is not None:
            parts.append(f"vol={volume}%")
        if (source := ds.get("input_source")) is not None:
            parts.append(f"input={source}")

        lines.append(", ".join(parts))

    return "\n".join(lines)


def _format_memories(memories: list[dict[str, Any]]) -> str:
    """Render memory entries as a compact text block."""
    if not memories:
        return ""
    lines: list[str] = []
    for mem in memories:
        content = mem.get("content", "")
        if content:
            lines.append(f"- {content}")
    return "\n".join(lines)


def build_system_prompt(
    device_states: list[dict[str, Any]] | None = None,
    memories: list[dict[str, Any]] | None = None,
) -> str:
    """Assemble the full system prompt with live context.

    Parameters
    ----------
    device_states:
        A list of device-state dicts (serialised ``DeviceState`` models).
        If ``None`` or empty, a note about no devices is included.
    memories:
        A list of memory dicts with at least a ``"content"`` key.
        If ``None`` or empty, the memory section is omitted.

    Returns
    -------
    str
        The complete system prompt ready to be sent to the LLM.
    """
    now = datetime.now()
    time_label = _time_of_day_greeting()

    sections: list[str] = [HAL_SYSTEM_PROMPT]

    # -- Current time context --
    sections.append(
        f"\n\nCurrent context:\n"
        f"- Date/time: {now.strftime('%A, %B %d, %Y %I:%M %p')}\n"
        f"- Time of day: {time_label}"
    )

    # -- Device states --
    states_text = _format_device_states(device_states or [])
    sections.append(f"\nCurrent device states:\n{states_text}")

    # -- Memories --
    if memories:
        mem_text = _format_memories(memories)
        if mem_text:
            sections.append(f"\nRelevant memories:\n{mem_text}")

    return "\n".join(sections)
