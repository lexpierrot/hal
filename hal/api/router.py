"""Main API router — aggregates all endpoint routers."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from hal.api.deps import get_ctx
from hal.core.context import AppContext
from hal.models.api import StatusResponse

from hal.api import devices, automations, chat, websocket

api_router = APIRouter()

# Include sub-routers
api_router.include_router(devices.router)
api_router.include_router(automations.router)
api_router.include_router(chat.router)
api_router.include_router(websocket.router)


@api_router.get("/status", response_model=StatusResponse)
async def get_status(ctx: AppContext = Depends(get_ctx)) -> StatusResponse:
    registry = ctx.device_registry
    engine = ctx.get("automation_engine")

    return StatusResponse(
        name=ctx.config.name,
        version="0.1.0",
        voice_enabled=ctx.config.voice.enabled,
        mqtt_connected=ctx.mqtt._connected if ctx.mqtt else False,
        device_count=len(registry.list_devices()) if registry else 0,
        automation_count=len(engine.list_rules()) if engine else 0,
    )
