"""Device API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from hal.api.deps import get_registry
from hal.core.registry import DeviceRegistry
from hal.exceptions import DeviceError, DeviceOfflineError
from hal.models.api import (
    DeviceCommandRequest,
    DeviceCommandResponse,
    DeviceListResponse,
    DeviceStateResponse,
)
from hal.models.device import DeviceCommand

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("", response_model=DeviceListResponse)
async def list_devices(registry: DeviceRegistry = Depends(get_registry)) -> DeviceListResponse:
    return DeviceListResponse(devices=registry.list_devices())


@router.get("/states", response_model=DeviceStateResponse)
async def list_states(registry: DeviceRegistry = Depends(get_registry)) -> DeviceStateResponse:
    return DeviceStateResponse(states=registry.list_states())


@router.post("/command", response_model=DeviceCommandResponse)
async def send_command(
    req: DeviceCommandRequest,
    registry: DeviceRegistry = Depends(get_registry),
) -> DeviceCommandResponse:
    try:
        result = await registry.execute(
            DeviceCommand(device_id=req.device_id, action=req.action, params=req.params)
        )
        return DeviceCommandResponse(success=True, result=result)
    except DeviceOfflineError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except DeviceError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{device_id}")
async def get_device(
    device_id: str,
    registry: DeviceRegistry = Depends(get_registry),
) -> dict:
    device = registry.get(device_id) or registry.get_by_name(device_id)
    if not device:
        raise HTTPException(status_code=404, detail=f"Device not found: {device_id}")
    return {
        "info": device.info.model_dump(),
        "state": device.state.model_dump(),
    }
