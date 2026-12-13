"""CRUD for apps and storage entries (created under a device, edited by id)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..db import get_session
from ..models import App, AppBase, Storage, StorageBase
from .devices import get_device_or_404

router = APIRouter(prefix="/api", tags=["apps", "storage"])


@router.post("/devices/{device_id}/apps", response_model=App, status_code=201)
def create_app(device_id: int, body: AppBase, session: Session = Depends(get_session)):
    get_device_or_404(session, device_id)
    item = App(**body.model_dump(), device_id=device_id)
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.put("/apps/{app_id}", response_model=App)
def update_app(app_id: int, body: AppBase, session: Session = Depends(get_session)):
    item = session.get(App, app_id)
    if not item:
        raise HTTPException(404, "App not found")
    for k, v in body.model_dump().items():
        setattr(item, k, v)
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.delete("/apps/{app_id}", status_code=204)
def delete_app(app_id: int, session: Session = Depends(get_session)):
    item = session.get(App, app_id)
    if not item:
        raise HTTPException(404, "App not found")
    session.delete(item)
    session.commit()


@router.post("/devices/{device_id}/storage", response_model=Storage, status_code=201)
def create_storage(device_id: int, body: StorageBase, session: Session = Depends(get_session)):
    get_device_or_404(session, device_id)
    if body.used_gb > body.capacity_gb:
        raise HTTPException(422, "used_gb cannot exceed capacity_gb")
    item = Storage(**body.model_dump(), device_id=device_id)
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.put("/storage/{storage_id}", response_model=Storage)
def update_storage(storage_id: int, body: StorageBase, session: Session = Depends(get_session)):
    item = session.get(Storage, storage_id)
    if not item:
        raise HTTPException(404, "Storage not found")
    if body.used_gb > body.capacity_gb:
        raise HTTPException(422, "used_gb cannot exceed capacity_gb")
    for k, v in body.model_dump().items():
        setattr(item, k, v)
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.delete("/storage/{storage_id}", status_code=204)
def delete_storage(storage_id: int, session: Session = Depends(get_session)):
    item = session.get(Storage, storage_id)
    if not item:
        raise HTTPException(404, "Storage not found")
    session.delete(item)
    session.commit()
