"""AI Assistant Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AssistantSource(BaseModel):
    type: str
    id: int
    title: str
    meta: Optional[str] = None
    link: Optional[str] = None


class AssistantAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=600)


class AssistantChatOut(BaseModel):
    id: int
    question: str
    answer: str
    category: str
    sources: List[AssistantSource] = []
    mode: str = "verified_db"
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
