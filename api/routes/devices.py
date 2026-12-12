"""Device management routes for the Phase 1 local controller."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Body, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter(tags=["Devices"])
_devices: dict[str, "DeviceStatusResponse"] = {}


class DeviceConnectRequest(BaseModel):
    serial: str = Field(..., min_length=1, description="ADB device serial")
    model: Optional[str] = None


class DeviceDisconnectRequest(BaseModel):
    serial: str = Field(..., min_length=1)


class DeviceStatusResponse(BaseModel):
    serial: str
    model: Optional[str] = None
    android_version: Optional[str] = None
    connection_state: str = "connected"
    auth_status: str = "authorized"
    battery_level: int = -1
    last_seen_at: Optional[datetime] = None


@router.get("/devices", response_model=list[DeviceStatusResponse])
async def list_devices() -> list[DeviceStatusResponse]:
    return list(_devices.values())


@router.post("/connect", response_model=DeviceStatusResponse)
@router.post("/devices/connect", response_model=DeviceStatusResponse, include_in_schema=False)
async def connect_device(request: DeviceConnectRequest) -> DeviceStatusResponse:
    device = DeviceStatusResponse(
        serial=request.serial,
        model=request.model,
        connection_state="connected",
        auth_status="authorized",
        last_seen_at=datetime.now(timezone.utc),
    )
    _devices[request.serial] = device
    return device


@router.delete("/disconnect")
async def disconnect_device(
    serial: Optional[str] = Query(default=None),
    request: Optional[DeviceDisconnectRequest] = Body(default=None),
) -> dict[str, str]:
    requested_serial = serial if isinstance(serial, str) and serial else (request.serial if request else None)
    if not requested_serial:
        raise HTTPException(status_code=422, detail="serial is required")
    if requested_serial not in _devices:
        raise HTTPException(status_code=404, detail="device not found")
    _devices.pop(requested_serial)
    return {"serial": requested_serial, "status": "disconnected"}


__all__ = ["DeviceConnectRequest", "DeviceDisconnectRequest", "DeviceStatusResponse", "list_devices", "connect_device", "disconnect_device", "router"]
