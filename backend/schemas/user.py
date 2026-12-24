"""User and Department Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from backend.models.user import UserRole


class DepartmentBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    code: str = Field(..., min_length=2, max_length=20)
    description: Optional[str] = None
    hod_name: Optional[str] = Field(default=None, max_length=120)


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    code: Optional[str] = Field(default=None, min_length=2, max_length=20)
    description: Optional[str] = None
    hod_name: Optional[str] = Field(default=None, max_length=120)


class DepartmentOut(DepartmentBase):
    id: int
    created_at: datetime
    user_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    department_code: Optional[str] = None
    roll_number: Optional[str] = None
    semester: Optional[int] = None
    phone: Optional[str] = None
    designation: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserProfileUpdate(BaseModel):
    """Fields a user is allowed to update on their own profile (NO role or is_active!)."""
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=30)
    semester: Optional[int] = Field(default=None, ge=1, le=8)
    department_id: Optional[int] = None
    current_password: Optional[str] = Field(default=None, max_length=128)
    new_password: Optional[str] = Field(default=None, min_length=6, max_length=128)


class AdminUserCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    role: UserRole = UserRole.STUDENT
    department_id: Optional[int] = None
    roll_number: Optional[str] = Field(default=None, max_length=50)
    semester: Optional[int] = Field(default=None, ge=1, le=8)
    phone: Optional[str] = Field(default=None, max_length=30)
    designation: Optional[str] = Field(default=None, max_length=100)

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("password")
    @classmethod
    def check_password_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Password cannot be blank or whitespace only.")
        return value


class AdminUserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role: Optional[UserRole] = None
    department_id: Optional[int] = None
    roll_number: Optional[str] = Field(default=None, max_length=50)
    semester: Optional[int] = Field(default=None, ge=1, le=8)
    phone: Optional[str] = Field(default=None, max_length=30)
    designation: Optional[str] = Field(default=None, max_length=100)
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)
