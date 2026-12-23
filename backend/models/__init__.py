"""SQLAlchemy models package."""
from backend.models.academic import AcademicRecord
from backend.models.assistant_chat import AssistantChat
from backend.models.campus_info import CollegeInfo, SportsResult
from backend.models.complaint import Complaint, ComplaintStatus, ComplaintUpdate
from backend.models.department import Department, SystemSetting
from backend.models.document import Document
from backend.models.event import Event
from backend.models.lms import (
    Attendance,
    Book,
    BookIssue,
    Course,
    Enrollment,
    Result,
    TimetableSlot,
)
from backend.models.notice import Notice
from backend.models.notification import Notification
from backend.models.user import User, UserRole

__all__ = [
    "Department",
    "SystemSetting",
    "User",
    "UserRole",
    "Notice",
    "Event",
    "AcademicRecord",
    "Complaint",
    "ComplaintStatus",
    "ComplaintUpdate",
    "Document",
    "Notification",
    "AssistantChat",
    "CollegeInfo",
    "SportsResult",
    "Course",
    "Enrollment",
    "TimetableSlot",
    "Attendance",
    "Result",
    "Book",
    "BookIssue",
]
