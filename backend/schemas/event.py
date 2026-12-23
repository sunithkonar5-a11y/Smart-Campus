"""Event Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class EventCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5)
    category: str = Field(default="Technical", max_length=60)
    event_date: datetime
    end_date: Optional[datetime] = None
    venue: str = Field(..., min_length=2, max_length=200)
    organizer: Optional[str] = Field(default=None, max_length=150)
    registration_link: Optional[str] = Field(default=None, max_length=500)
    is_featured: bool = False


class EventUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    description: Optional[str] = Field(default=None, min_length=5)
    category: Optional[str] = Field(default=None, max_length=60)
    event_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    venue: Optional[str] = Field(default=None, min_length=2, max_length=200)
    organizer: Optional[str] = Field(default=None, max_length=150)
    registration_link: Optional[str] = Field(default=None, max_length=500)
    is_featured: Optional[bool] = None


class EventOut(BaseModel):
    id: int
    title: str
    description: str
    category: str
    event_date: datetime
    end_date: Optional[datetime] = None
    venue: str
    organizer: Optional[str] = None
    registration_link: Optional[str] = None
    is_featured: bool
    is_upcoming: bool = True
    created_by_id: Optional[int] = None
    created_by_name: Optional[str] = None
    attachment_name: Optional[str] = None
    has_attachment: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
