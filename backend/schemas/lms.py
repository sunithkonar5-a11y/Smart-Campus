"""Pydantic schemas for courses, enrollments, timetable, attendance, results, and library."""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CourseCreate(BaseModel):
    department_id: int
    faculty_id: Optional[int] = None
    code: str = Field(..., min_length=2, max_length=20)
    title: str = Field(..., min_length=2, max_length=120)
    semester: int = Field(..., ge=1, le=8)
    credits: int = Field(default=3, ge=1, le=10)
    data_source: str = Field(default="verified_operational", max_length=40)


class CourseUpdate(BaseModel):
    department_id: Optional[int] = None
    faculty_id: Optional[int] = None
    code: Optional[str] = Field(default=None, min_length=2, max_length=20)
    title: Optional[str] = Field(default=None, min_length=2, max_length=120)
    semester: Optional[int] = Field(default=None, ge=1, le=8)
    credits: Optional[int] = Field(default=None, ge=1, le=10)
    is_active: Optional[bool] = None
    data_source: Optional[str] = Field(default=None, max_length=40)


class CourseOut(BaseModel):
    id: int
    department_id: int
    department_name: str
    department_code: str
    faculty_id: Optional[int]
    faculty_name: str
    code: str
    title: str
    semester: int
    credits: int
    data_source: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EnrollmentCreate(BaseModel):
    student_id: int
    course_id: int
    data_source: str = Field(default="verified_operational", max_length=40)


class TimetableCreate(BaseModel):
    course_id: int
    day_of_week: str = Field(..., min_length=3, max_length=15)
    start_time: str = Field(..., min_length=4, max_length=10)
    end_time: str = Field(default="", max_length=10)
    room: str = Field(..., min_length=1, max_length=40)
    data_source: str = Field(default="verified_operational", max_length=40)


class TimetableUpdate(BaseModel):
    course_id: Optional[int] = None
    day_of_week: Optional[str] = Field(default=None, min_length=3, max_length=15)
    start_time: Optional[str] = Field(default=None, min_length=4, max_length=10)
    end_time: Optional[str] = Field(default=None, max_length=10)
    room: Optional[str] = Field(default=None, min_length=1, max_length=40)
    is_active: Optional[bool] = None
    data_source: Optional[str] = Field(default=None, max_length=40)


class TimetableOut(BaseModel):
    id: int
    course_id: int
    course_code: str
    course_title: str
    faculty_name: str
    day_of_week: str
    start_time: str
    end_time: str
    room: str
    data_source: str
    is_active: bool


class AttendanceCreate(BaseModel):
    student_id: int
    course_id: int
    class_date: date
    status: str = Field(..., pattern="^(Present|Absent|Late)$")
    data_source: str = Field(default="verified_operational", max_length=40)


class ResultUpsert(BaseModel):
    student_id: int
    course_id: int
    internal_marks: int = Field(..., ge=0, le=100)
    exam_marks: int = Field(..., ge=0, le=100)
    data_source: str = Field(default="verified_operational", max_length=40)


class BookCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    author: str = Field(default="", max_length=120)
    category: str = Field(default="General", max_length=60)
    total_copies: int = Field(..., ge=0, le=1000)
    data_source: str = Field(default="verified_operational", max_length=40)


class BookUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=160)
    author: Optional[str] = Field(default=None, max_length=120)
    category: Optional[str] = Field(default=None, max_length=60)
    total_copies: Optional[int] = Field(default=None, ge=0, le=1000)
    is_active: Optional[bool] = None
    data_source: Optional[str] = Field(default=None, max_length=40)


class BookOut(BaseModel):
    id: int
    title: str
    author: str
    category: str
    total_copies: int
    issued_copies: int
    available_copies: int
    data_source: str
    is_active: bool
    created_at: datetime


class BookIssueCreate(BaseModel):
    book_id: int
    student_id: int
    issue_date: date
    due_date: date
    data_source: str = Field(default="verified_operational", max_length=40)
