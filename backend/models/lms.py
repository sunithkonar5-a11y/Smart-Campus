"""SQLAlchemy models integrating smartcampus_db.sql design into SmartCampus.

Existing tables reused (no duplicates created):
- departments      -> backend.models.department.Department
- faculty/students -> backend.models.user.User (differentiated by role)
- notices          -> backend.models.notice.Notice
- complaints       -> backend.models.complaint.Complaint
- chatbot_logs     -> backend.models.assistant_chat.AssistantChat

New SQLite & PostgreSQL compatible tables added here:
- courses, enrollments, timetable, attendance, results, books, book_issues

Every new table carries:
- data_source: distinguishes verified_college_info, verified_operational, and synthetic_demo
- soft deactivation (is_active) where appropriate so records are never lost
"""
from datetime import date, datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base

# Allowed provenance values used across the application and AI assistant.
DATA_SOURCE_VERIFIED_COLLEGE = "verified_college_info"
DATA_SOURCE_VERIFIED_OPERATIONAL = "verified_operational"
DATA_SOURCE_SYNTHETIC_DEMO = "synthetic_demo"


def get_utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc)


class Course(Base):
    """Academic courses linked to a department and an assigned faculty user."""

    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    department_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    faculty_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    semester: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    credits: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    data_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default=DATA_SOURCE_VERIFIED_OPERATIONAL
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utc_now, nullable=False
    )

    department = relationship("Department", foreign_keys=[department_id])
    faculty = relationship("User", foreign_keys=[faculty_id])


class Enrollment(Base):
    """Maps students (users with role='student') to the courses they are enrolled in."""

    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", name="uq_enrollment_student_course"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    data_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default=DATA_SOURCE_VERIFIED_OPERATIONAL
    )
    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utc_now, nullable=False
    )

    student = relationship("User", foreign_keys=[student_id])
    course = relationship("Course", foreign_keys=[course_id])


class TimetableSlot(Base):
    """Weekly class timetable entries for active courses."""

    __tablename__ = "timetable"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    day_of_week: Mapped[str] = mapped_column(String(15), nullable=False, index=True)
    # Stored as HH:MM (24-hour string) for clean SQLite & PostgreSQL compatibility.
    start_time: Mapped[str] = mapped_column(String(10), nullable=False)
    end_time: Mapped[str] = mapped_column(String(10), nullable=False, default="")
    room: Mapped[str] = mapped_column(String(40), nullable=False)
    data_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default=DATA_SOURCE_VERIFIED_OPERATIONAL
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    course = relationship("Course", foreign_keys=[course_id])


class Attendance(Base):
    """Per-student daily attendance records (Present, Absent, or Late)."""

    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", "class_date", name="uq_attendance_day"),
        CheckConstraint("status IN ('Present', 'Absent', 'Late')", name="ck_attendance_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    class_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(15), nullable=False)
    data_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default=DATA_SOURCE_VERIFIED_OPERATIONAL
    )

    student = relationship("User", foreign_keys=[student_id])
    course = relationship("Course", foreign_keys=[course_id])


class Result(Base):
    """Per-student examination marks for enrolled courses."""

    __tablename__ = "results"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", name="uq_result_student_course"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    internal_marks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    exam_marks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    data_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default=DATA_SOURCE_VERIFIED_OPERATIONAL
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now, nullable=False
    )

    student = relationship("User", foreign_keys=[student_id])
    course = relationship("Course", foreign_keys=[course_id])


class Book(Base):
    """Central library book catalog with copy counts and soft deactivation."""

    __tablename__ = "books"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    author: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(60), nullable=False, index=True, default="General")
    total_copies: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    data_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default=DATA_SOURCE_VERIFIED_OPERATIONAL
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utc_now, nullable=False
    )


class BookIssue(Base):
    """Tracks books issued to students and their due/return dates."""

    __tablename__ = "book_issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    book_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("books.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    return_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_source: Mapped[str] = mapped_column(
        String(40), nullable=False, default=DATA_SOURCE_VERIFIED_OPERATIONAL
    )

    book = relationship("Book", foreign_keys=[book_id])
    student = relationship("User", foreign_keys=[student_id])
