"""Rich terminal device status dashboard."""

from __future__ import annotations

import asyncio

import httpx
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout

from hal.config import HalConfig

console = Console()


def build_device_table(devices: list[dict], states: list[dict]) -> Table:
    """Build a Rich table of device states."""
    table = Table(title="Devices", expand=True)
    table.add_column("Name", style="cyan")
    table.add_column("Type", style="green")
    table.add_column("Room", style="yellow")
    table.add_column("Status", style="bold")
    table.add_column("State", style="white")

    state_map = {s["device_id"]: s for s in states}

    for dev in devices:
        device_id = dev["device_id"]
        state = state_map.get(device_id, {})

        status_style = "green" if dev.get("status") == "online" else "red"
        status_text = f"[{status_style}]{dev.get('status', 'unknown')}[/{status_style}]"

        state_parts: list[str] = []
        if "is_on" in state:
            state_parts.append("ON" if state["is_on"] else "OFF")
        if state.get("brightness") is not None:
            state_parts.append(f"Bri: {state['brightness']}%")
        if state.get("temperature") is not None:
            state_parts.append(f"Temp: {state['temperature']}°F")
        if state.get("target_temperature") is not None:
            state_parts.append(f"Target: {state['target_temperature']}°F")
        if state.get("volume") is not None:
            state_parts.append(f"Vol: {state['volume']}")
        if state.get("input_source"):
            state_parts.append(f"Input: {state['input_source']}")

        table.add_row(
            dev.get("name", device_id),
            dev.get("device_type", "?"),
            dev.get("room", ""),
            status_text,
            " | ".join(state_parts) or "-",
        )

    return table


async def run_dashboard(config: HalConfig) -> None:
    """Live-updating device dashboard."""
    base_url = f"http://{config.api.host}:{config.api.port}"

    console.print(
        Panel("HAL Device Dashboard — Press Ctrl+C to exit", border_style="red")
    )

    async with httpx.AsyncClient(base_url=base_url, timeout=10) as client:
        try:
            await client.get("/api/status")
        except httpx.ConnectError:
            console.print("[bold red]Cannot connect to HAL server.[/bold red]")
            return

        with Live(console=console, refresh_per_second=1) as live:
            while True:
                try:
                    dev_resp = await client.get("/api/devices")
                    state_resp = await client.get("/api/devices/states")

                    devices = dev_resp.json().get("devices", [])
                    states = state_resp.json().get("states", [])

                    table = build_device_table(devices, states)
                    live.update(table)

                except httpx.ConnectError:
                    live.update(Panel("[bold red]Connection lost[/bold red]"))
                except KeyboardInterrupt:
                    break
                except Exception:
                    pass

                await asyncio.sleep(2)
