"""Complaint and ComplaintUpdate Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from backend.models.complaint import ComplaintStatus


class ComplaintCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    category: str = Field(..., min_length=2, max_length=60)
    description: str = Field(..., min_length=10)
    priority: str = Field(default="Normal", max_length=20)


class ComplaintStatusUpdate(BaseModel):
    status: ComplaintStatus
    comment: Optional[str] = Field(default=None, max_length=1000)


class ComplaintProgressCreate(BaseModel):
    comment: str = Field(..., min_length=2, max_length=1500)
    status: Optional[ComplaintStatus] = None


class ComplaintAssignRequest(BaseModel):
    assigned_to_id: int
    comment: Optional[str] = Field(default=None, max_length=1000)


class ComplaintUpdateOut(BaseModel):
    id: int
    complaint_id: int
    updated_by_id: Optional[int] = None
    updated_by_name: Optional[str] = None
    updated_by_role: Optional[str] = None
    status: str
    comment: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ComplaintOut(BaseModel):
    id: int
    ticket_number: str
    title: str
    category: str
    description: str
    status: ComplaintStatus
    priority: str
    student_id: int
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    assigned_to_id: Optional[int] = None
    assigned_to_name: Optional[str] = None
    attachment_name: Optional[str] = None
    has_attachment: bool = False
    created_at: datetime
    updated_at: datetime
    updates: List[ComplaintUpdateOut] = []

    model_config = ConfigDict(from_attributes=True)
