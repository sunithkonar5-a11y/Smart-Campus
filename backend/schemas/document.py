"""Document Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    category: str
    file_name: str
    file_type: str
    file_size_bytes: int
    uploaded_by_id: Optional[int] = None
    uploaded_by_name: Optional[str] = None
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)
