"""Notice Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class NoticeCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5)
    category: str = Field(default="General", max_length=60)
    department_id: Optional[int] = None
    is_important: bool = False
    status: str = Field(default="Published", max_length=30)


class NoticeUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    description: Optional[str] = Field(default=None, min_length=5)
    category: Optional[str] = Field(default=None, max_length=60)
    department_id: Optional[int] = None
    is_important: Optional[bool] = None
    status: Optional[str] = Field(default=None, max_length=30)


class NoticeOut(BaseModel):
    id: int
    title: str
    description: str
    category: str
    publisher_id: Optional[int] = None
    publisher_name: Optional[str] = None
    publisher_role: Optional[str] = None
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    is_important: bool
    status: str
    attachment_name: Optional[str] = None
    has_attachment: bool = False
    published_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
