"""Rich terminal chat interface for HAL."""

from __future__ import annotations

import httpx
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.theme import Theme

from hal.config import HalConfig

console = Console(
    theme=Theme({
        "hal": "bold red",
        "user": "bold cyan",
        "info": "dim",
    })
)


async def run_chat(config: HalConfig) -> None:
    """Interactive chat loop with HAL via the REST API."""
    base_url = f"http://{config.api.host}:{config.api.port}"
    session_id: str | None = None

    console.print(
        Panel(
            "[hal]HAL 9000[/hal] Home Automation System\n"
            "[info]Type your message or 'quit' to exit.[/info]",
            title="HAL",
            border_style="red",
        )
    )

    async with httpx.AsyncClient(base_url=base_url, timeout=60) as client:
        # Check if server is running
        try:
            resp = await client.get("/api/status")
            status = resp.json()
            console.print(f"[info]Connected. {status.get('device_count', 0)} devices online.[/info]\n")
        except httpx.ConnectError:
            console.print("[bold red]Cannot connect to HAL server. Is it running?[/bold red]")
            console.print(f"[info]Expected at {base_url}. Run 'hal serve' first.[/info]")
            return

        while True:
            try:
                user_input = Prompt.ask("\n[user]You[/user]")
            except (KeyboardInterrupt, EOFError):
                break

            if user_input.lower() in ("quit", "exit", "q"):
                break

            if not user_input.strip():
                continue

            try:
                resp = await client.post(
                    "/api/chat",
                    json={"message": user_input, "session_id": session_id},
                )
                data = resp.json()
                session_id = data.get("session_id", session_id)
                response = data.get("response", "No response.")

                console.print(f"\n[hal]HAL:[/hal] {response}")

            except httpx.ConnectError:
                console.print("[bold red]Lost connection to HAL server.[/bold red]")
                break
            except Exception as e:
                console.print(f"[bold red]Error: {e}[/bold red]")

    console.print("\n[info]Goodbye.[/info]")
