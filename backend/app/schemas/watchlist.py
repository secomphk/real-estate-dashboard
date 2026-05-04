"""관심 매물 Pydantic 스키마."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.property import PropertyResponse


class WatchlistAdd(BaseModel):
    property_id: UUID
    session_id: str = Field(..., min_length=1, max_length=200)


class WatchlistItem(BaseModel):
    id: UUID
    session_id: str
    created_at: datetime
    property: PropertyResponse

    model_config = {"from_attributes": True}
