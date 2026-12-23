"""User ORM model and roles."""
from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserRole(str, enum.Enum):
    STUDENT = "student"
    FACULTY = "faculty"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", values_callable=lambda obj: [e.value for e in obj]),
        nullable=False,
        default=UserRole.STUDENT,
        index=True,
    )
    department_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    roll_number: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True)
    semester: Mapped[int | None] = mapped_column(Integer, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    designation: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    department = relationship("Department", back_populates="users")
    notices = relationship("Notice", back_populates="publisher", foreign_keys="Notice.publisher_id")
    events = relationship("Event", back_populates="creator", foreign_keys="Event.created_by_id")
    submitted_complaints = relationship(
        "Complaint", back_populates="student", foreign_keys="Complaint.student_id"
    )
    assigned_complaints = relationship(
        "Complaint", back_populates="assigned_to", foreign_keys="Complaint.assigned_to_id"
    )
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    assistant_chats = relationship("AssistantChat", back_populates="user", cascade="all, delete-orphan")
