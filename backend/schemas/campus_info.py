"""Pydantic schemas for validating college_info and sports_results API data."""
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


# BaseModel from Pydantic automatically validates incoming JSON types and lengths.
# Field(...) with "..." means the field is required and cannot be left out.
class CollegeInfoCreate(BaseModel):
    """Data required when an admin creates a new college_info entry."""

    topic: str = Field(..., min_length=2, max_length=120)
    details: str = Field(..., min_length=2)


class CollegeInfoUpdate(BaseModel):
    """Data required when an admin edits an existing college_info entry."""

    topic: str = Field(..., min_length=2, max_length=120)
    details: str = Field(..., min_length=2)


class CollegeInfoOut(BaseModel):
    """Data returned to the frontend when reading a college_info entry."""

    id: int
    topic: str
    details: str
    updated_at: datetime

    # from_attributes=True lets Pydantic read fields directly from SQLAlchemy objects.
    model_config = ConfigDict(from_attributes=True)


class SportsResultCreate(BaseModel):
    """Data required when an admin creates a new sports_results entry."""

    game: str = Field(..., min_length=2, max_length=150)
    result: str = Field(..., min_length=2)
    match_date: date


class SportsResultUpdate(BaseModel):
    """Data required when an admin edits an existing sports_results entry."""

    game: str = Field(..., min_length=2, max_length=150)
    result: str = Field(..., min_length=2)
    match_date: date


class SportsResultOut(BaseModel):
    """Data returned to the frontend when reading a sports_results entry."""

    id: int
    game: str
    result: str
    match_date: date

    model_config = ConfigDict(from_attributes=True)
