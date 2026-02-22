"""WebSocket endpoint for real-time state updates and chat streaming."""

from __future__ import annotations

import json
import time
from typing import Any

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from hal.core.context import AppContext

log = structlog.stdlib.get_logger()

router = APIRouter()


class ConnectionManager:
    """Manages active WebSocket connections."""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.append(websocket)
        log.info("ws.connected", count=len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self._connections:
            self._connections.remove(websocket)
        log.info("ws.disconnected", count=len(self._connections))

    async def broadcast(self, message: dict[str, Any]) -> None:
        """Send a message to all connected clients."""
        data = json.dumps(message)
        disconnected: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_text(data)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            self.disconnect(ws)

    async def send_to(self, websocket: WebSocket, message: dict[str, Any]) -> None:
        """Send a message to a specific client."""
        await websocket.send_text(json.dumps(message))


manager = ConnectionManager()


def get_manager() -> ConnectionManager:
    return manager


def _build_device_list(ctx: AppContext) -> list[dict[str, Any]]:
    """Build device list in the format the frontend expects."""
    devices = []
    if ctx.device_registry:
        for device_id, device in ctx.device_registry._devices.items():
            devices.append({
                "id": device_id,
                "name": device.name,
                "type": device.device_type.value,
                "online": device.is_online,
                "state": device.state.model_dump(mode="json"),
            })
    return devices


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    ctx: AppContext = websocket.app.state.ctx

    # Send initial state immediately so frontend knows we're connected
    try:
        # Send current pipeline state
        pipeline = ctx.get("voice_pipeline")
        current_state = pipeline.state.value if pipeline else "idle"
        await manager.send_to(websocket, {
            "type": "state_change",
            "state": current_state,
        })

        # Send current device list
        devices = _build_device_list(ctx)
        await manager.send_to(websocket, {
            "type": "devices",
            "devices": devices,
        })
    except Exception:
        log.warning("ws.initial_state.failed", exc_info=True)

    # Subscribe to events and forward to WebSocket clients
    async def on_device_state(device_id: str = "", **kw: Any) -> None:
        # Re-fetch the device to get current full state
        device_data = None
        if ctx.device_registry:
            device = ctx.device_registry._devices.get(device_id)
            if device:
                device_data = {
                    "id": device_id,
                    "name": device.name,
                    "type": device.device_type.value,
                    "online": device.is_online,
                    "state": device.state.model_dump(mode="json"),
                }
        if device_data:
            await manager.broadcast({
                "type": "device_update",
                "device": device_data,
            })

    async def on_voice_state(state: str = "", **kw: Any) -> None:
        await manager.broadcast({
            "type": "state_change",
            "state": state,
        })

    if ctx.event_bus:
        ctx.event_bus.on("device.state_changed", on_device_state)
        ctx.event_bus.on("voice.state_changed", on_voice_state)

    try:
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                msg_type = message.get("type", "")

                if msg_type == "chat":
                    text = message.get("text", "")
                    brain_router = ctx.get("brain_router")
                    if brain_router:
                        response = await brain_router.process(text)
                        await manager.send_to(websocket, {
                            "type": "chat_message",
                            "message": {
                                "id": f"msg-{time.time_ns()}",
                                "role": "assistant",
                                "content": response,
                                "timestamp": time.time(),
                            },
                        })

                elif msg_type == "command":
                    from hal.models.device import DeviceCommand

                    if ctx.device_registry:
                        cmd = DeviceCommand(**message.get("data", {}))
                        result = await ctx.device_registry.execute(cmd)
                        await manager.send_to(websocket, {
                            "type": "command_result",
                            "result": result,
                        })

            except json.JSONDecodeError:
                await manager.send_to(websocket, {
                    "type": "error",
                    "message": "Invalid JSON",
                })

    except WebSocketDisconnect:
        pass
    except Exception:
        log.warning("ws.handler.error", exc_info=True)
    finally:
        manager.disconnect(websocket)
        if ctx.event_bus:
            ctx.event_bus.off("device.state_changed", on_device_state)
            ctx.event_bus.off("voice.state_changed", on_voice_state)
