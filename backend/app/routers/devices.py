import re
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import field_validator
from sqlmodel import Session, select

from ..db import get_session
from ..models import App, Device, DeviceBase, Storage, utcnow
from ..ssh import KEY_RE

router = APIRouter(prefix="/api/devices", tags=["devices"])


def _check_key(value: Optional[str]) -> Optional[str]:
    if value and not KEY_RE.match(value):
        raise ValueError("ssh_key_ref must be a file name, not a path")
    return value or None


class DeviceCreate(DeviceBase):
    @field_validator("ssh_key_ref")
    @classmethod
    def _k(cls, v):
        return _check_key(v)


class DeviceUpdate(DeviceCreate):
    pass


class DeviceRead(DeviceBase):
    id: int
    app_count: int = 0
    storage_total_gb: float = 0
    storage_used_gb: float = 0


def _read(d: Device) -> DeviceRead:
    return DeviceRead(
        **d.model_dump(),
        app_count=len(d.apps),
        storage_total_gb=sum(s.capacity_gb for s in d.storage),
        storage_used_gb=sum(s.used_gb for s in d.storage),
    )


def get_device_or_404(session: Session, device_id: int) -> Device:
    device = session.get(Device, device_id)
    if not device:
        raise HTTPException(404, "Device not found")
    return device


@router.get("", response_model=List[DeviceRead])
def list_devices(session: Session = Depends(get_session)):
    return [_read(d) for d in session.exec(select(Device).order_by(Device.name)).all()]


@router.post("", response_model=DeviceRead, status_code=201)
def create_device(body: DeviceCreate, session: Session = Depends(get_session)):
    device = Device.model_validate(body)
    session.add(device)
    session.commit()
    session.refresh(device)
    return _read(device)


@router.get("/{device_id}", response_model=DeviceRead)
def get_device(device_id: int, session: Session = Depends(get_session)):
    return _read(get_device_or_404(session, device_id))


@router.put("/{device_id}", response_model=DeviceRead)
def update_device(device_id: int, body: DeviceUpdate, session: Session = Depends(get_session)):
    device = get_device_or_404(session, device_id)
    for key, value in body.model_dump().items():
        setattr(device, key, value)
    device.updated_at = utcnow()
    session.add(device)
    session.commit()
    session.refresh(device)
    return _read(device)


@router.delete("/{device_id}", status_code=204)
def delete_device(device_id: int, session: Session = Depends(get_session)):
    session.delete(get_device_or_404(session, device_id))
    session.commit()


@router.get("/{device_id}/apps", response_model=List[App])
def list_apps(device_id: int, session: Session = Depends(get_session)):
    return get_device_or_404(session, device_id).apps


@router.get("/{device_id}/storage", response_model=List[Storage])
def list_storage(device_id: int, session: Session = Depends(get_session)):
    return get_device_or_404(session, device_id).storage
