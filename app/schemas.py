from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MonitorBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    url: str = Field(min_length=1, max_length=2048)
    interval_seconds: int = Field(default=60, ge=10, le=86400)
    timeout_seconds: int = Field(default=10, ge=1, le=120)
    expected_status: int = Field(default=200, ge=100, le=599)
    enabled: bool = True


class MonitorCreate(MonitorBase):
    pass


class MonitorRead(MonitorBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class CheckRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    monitor_id: int
    checked_at: datetime
    status_code: int | None
    response_ms: int | None
    is_up: bool
    error: str | None
    tls_expires_at: datetime | None