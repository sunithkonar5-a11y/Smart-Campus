"""AcademicRecord Pydantic schemas."""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AcademicCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    category: str = Field(..., min_length=2, max_length=60)
    description: str = Field(..., min_length=3)
    department_id: Optional[int] = None
    semester: Optional[int] = Field(default=None, ge=1, le=8)
    academic_year: Optional[str] = Field(default="2026-27", max_length=20)
    event_date: Optional[date] = None
    end_date: Optional[date] = None
    subject_code: Optional[str] = Field(default=None, max_length=40)
    time_slot: Optional[str] = Field(default=None, max_length=60)
    venue: Optional[str] = Field(default=None, max_length=120)


class AcademicUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    category: Optional[str] = Field(default=None, min_length=2, max_length=60)
    description: Optional[str] = Field(default=None, min_length=3)
    department_id: Optional[int] = None
    semester: Optional[int] = Field(default=None, ge=1, le=8)
    academic_year: Optional[str] = Field(default=None, max_length=20)
    event_date: Optional[date] = None
    end_date: Optional[date] = None
    subject_code: Optional[str] = Field(default=None, max_length=40)
    time_slot: Optional[str] = Field(default=None, max_length=60)
    venue: Optional[str] = Field(default=None, max_length=120)


class AcademicOut(BaseModel):
    id: int
    title: str
    category: str
    description: str
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    department_code: Optional[str] = None
    semester: Optional[int] = None
    academic_year: Optional[str] = None
    event_date: Optional[date] = None
    end_date: Optional[date] = None
    subject_code: Optional[str] = None
    time_slot: Optional[str] = None
    venue: Optional[str] = None
    created_by_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
