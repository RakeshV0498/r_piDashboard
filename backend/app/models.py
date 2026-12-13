from datetime import datetime, timezone
from typing import List, Optional

from sqlmodel import Field, Relationship, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DeviceBase(SQLModel):
    name: str = Field(min_length=1, max_length=100, index=True)
    model: str = "Pi 4"
    hostname: Optional[str] = None
    ip_address: Optional[str] = None
    mac: Optional[str] = None
    os: Optional[str] = None
    os_version: Optional[str] = None
    ram_gb: Optional[float] = None
    location: Optional[str] = None
    role: Optional[str] = None
    notes: Optional[str] = None
    status: str = "unknown"
    ssh_user: Optional[str] = None
    ssh_port: int = 22
    ssh_key_ref: Optional[str] = None  # file name inside KEYS_DIR


class Device(DeviceBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    apps: List["App"] = Relationship(
        back_populates="device",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    storage: List["Storage"] = Relationship(
        back_populates="device",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    actions: List["ActionLog"] = Relationship(
        back_populates="device",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class AppBase(SQLModel):
    name: str = Field(min_length=1, max_length=100)
    type: str = "docker"  # docker / systemd / manual
    version: Optional[str] = None
    port: Optional[int] = None
    url: Optional[str] = None
    status: str = "unknown"
    notes: Optional[str] = None


class App(AppBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    device_id: int = Field(foreign_key="device.id", index=True)
    device: Optional[Device] = Relationship(back_populates="apps")


class StorageBase(SQLModel):
    label: str = Field(min_length=1, max_length=100)
    type: str = "SD"  # SD / USB SSD / NVMe / HDD / NAS mount
    capacity_gb: float = Field(default=0, ge=0)
    used_gb: float = Field(default=0, ge=0)
    mount_point: Optional[str] = None
    filesystem: Optional[str] = None
    notes: Optional[str] = None


class Storage(StorageBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    device_id: int = Field(foreign_key="device.id", index=True)
    device: Optional[Device] = Relationship(back_populates="storage")


class ActionLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    device_id: int = Field(foreign_key="device.id", index=True)
    action: str
    arg: Optional[str] = None
    status: str = "running"  # running / success / failed
    output: str = ""
    exit_code: Optional[int] = None
    started_at: datetime = Field(default_factory=utcnow)
    finished_at: Optional[datetime] = None
    requested_by: str = "admin"
    device: Optional[Device] = Relationship(back_populates="actions")
