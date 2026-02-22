"""Main CLI entry point using Click + Rich."""

from __future__ import annotations

import asyncio

import click
import structlog

from hal.config import load_config
from hal.logging import setup_logging

log = structlog.stdlib.get_logger()


@click.group()
@click.option("--config", "-c", default=None, help="Path to config.yaml")
@click.pass_context
def cli(ctx: click.Context, config: str | None) -> None:
    """HAL: AI Home Automation System."""
    ctx.ensure_object(dict)
    ctx.obj["config_path"] = config


@cli.command()
@click.pass_context
def serve(ctx: click.Context) -> None:
    """Start the HAL server (FastAPI + voice pipeline)."""
    import uvicorn

    cfg = load_config(ctx.obj.get("config_path"))
    setup_logging(cfg.log_level, cfg.log_format)

    log.info("hal.serve", host=cfg.api.host, port=cfg.api.port)
    uvicorn.run(
        "hal.app:create_app",
        factory=True,
        host=cfg.api.host,
        port=cfg.api.port,
        log_level=cfg.log_level.lower(),
        ws="websockets",
    )


@cli.command()
@click.pass_context
def chat(ctx: click.Context) -> None:
    """Interactive chat with HAL in the terminal."""
    from hal.cli.chat import run_chat

    cfg = load_config(ctx.obj.get("config_path"))
    setup_logging(cfg.log_level, "console")
    asyncio.run(run_chat(cfg))


@cli.command()
@click.pass_context
def dashboard(ctx: click.Context) -> None:
    """Display device status dashboard in the terminal."""
    from hal.cli.dashboard import run_dashboard

    cfg = load_config(ctx.obj.get("config_path"))
    setup_logging(cfg.log_level, "console")
    asyncio.run(run_dashboard(cfg))


@cli.command()
def version() -> None:
    """Show HAL version."""
    from hal import __version__

    click.echo(f"HAL v{__version__}")


def main() -> None:
    cli(obj={})


if __name__ == "__main__":
    main()
