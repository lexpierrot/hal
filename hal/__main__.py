"""Entry point: python -m hal."""

from __future__ import annotations

import asyncio
import signal
import sys

import structlog
import uvicorn

from hal.config import load_config
from hal.logging import setup_logging

log = structlog.stdlib.get_logger()


def main() -> None:
    config = load_config()
    setup_logging(config.log_level, config.log_format)

    log.info("hal.starting", name=config.name, version="0.1.0")

    uvicorn.run(
        "hal.app:create_app",
        factory=True,
        host=config.api.host,
        port=config.api.port,
        log_level=config.log_level.lower(),
        ws="websockets",
    )


if __name__ == "__main__":
    main()
