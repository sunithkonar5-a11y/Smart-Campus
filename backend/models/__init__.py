"""SQLAlchemy models package."""
from backend.models.academic import AcademicRecord
from backend.models.assistant_chat import AssistantChat
from backend.models.complaint import Complaint, ComplaintStatus, ComplaintUpdate
from backend.models.department import Department, SystemSetting
from backend.models.document import Document
from backend.models.event import Event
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
]
