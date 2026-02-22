"""FastAPI application factory with lifespan management."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from hal.config import load_config
from hal.core.context import AppContext
from hal.core.events import EventBus
from hal.core.mqtt import MqttClient
from hal.core.registry import DeviceRegistry
from hal.logging import setup_logging

log = structlog.stdlib.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup and shutdown lifecycle."""
    config = load_config()
    setup_logging(config.log_level, config.log_format)

    # Build context
    event_bus = EventBus()
    mqtt = MqttClient(config.mqtt, event_bus)
    registry = DeviceRegistry(event_bus)

    ctx = AppContext(
        config=config,
        event_bus=event_bus,
        mqtt=mqtt,
        device_registry=registry,
    )
    app.state.ctx = ctx

    log.info("hal.startup", name=config.name)

    # Initialize database
    try:
        from hal.memory.migrations import run_migrations

        await run_migrations(config.database.path)

        from hal.memory.repository import Repository
        from hal.memory.store import MemoryStore

        repo = Repository(config.database.path)
        memory_store = MemoryStore(repo)
        ctx.set("memory_store", memory_store)
        ctx.set("repository", repo)
        log.info("db.initialized", path=config.database.path)
    except Exception:
        log.warning("db.init.failed", exc_info=True)

    # Initialize automation engine
    from hal.automation.engine import AutomationEngine

    automation_engine = AutomationEngine(ctx)
    ctx.set("automation_engine", automation_engine)

    # Start MQTT
    await mqtt.start()

    # Load plugins
    from hal.plugins.loader import load_plugins

    await load_plugins(ctx)

    # Initialize brain router
    try:
        from hal.brain.router import IntentRouter

        brain_router = IntentRouter(config=config.brain, ctx=ctx)
        ctx.set("brain_router", brain_router)
        log.info("brain.router.initialized")
    except Exception:
        log.warning("brain.router.init.failed", exc_info=True)

    # Register automation state triggers
    from hal.automation.triggers import register_state_triggers

    register_state_triggers(automation_engine, ctx)

    # Start voice pipeline if enabled
    if config.voice.enabled:
        try:
            from hal.voice.pipeline import VoicePipeline

            pipeline = VoicePipeline(ctx)
            ctx.set("voice_pipeline", pipeline)
            await pipeline.start()
            log.info("voice.pipeline.started")
        except Exception:
            log.warning("voice.pipeline.disabled", exc_info=True)

    yield

    # Shutdown
    log.info("hal.shutdown")
    if pipeline := ctx.get("voice_pipeline"):
        await pipeline.stop()
    await mqtt.stop()
    await registry.shutdown()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="HAL",
        description="AI Home Automation System",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Request logging
    from hal.api.middleware import RequestLoggingMiddleware

    app.add_middleware(RequestLoggingMiddleware)

    # API routes
    from hal.api.router import api_router

    app.include_router(api_router, prefix="/api")

    # WebSocket at root /ws (not under /api) for dashboard compatibility
    from hal.api.websocket import router as ws_router

    app.include_router(ws_router)

    # Serve hal-eye static build if it exists
    eye_path = Path(__file__).parent.parent / "hal-eye" / "dist"
    if eye_path.is_dir():
        app.mount("/", StaticFiles(directory=str(eye_path), html=True), name="hal-eye")

    return app
