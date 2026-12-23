"""Departments, System Settings, and Dashboard Statistics API routes."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database import get_db
from backend.dependencies import get_current_user, require_roles
from backend.models.academic import AcademicRecord
from backend.models.complaint import Complaint, ComplaintStatus
from backend.models.department import Department, SystemSetting
from backend.models.document import Document
from backend.models.event import Event
from backend.models.notice import Notice
from backend.models.notification import Notification
from backend.models.user import User, UserRole
from backend.schemas.user import DepartmentCreate, DepartmentOut, DepartmentUpdate
from backend.utils.date_helpers import ensure_utc

router = APIRouter(prefix="/api", tags=["Departments & Dashboard"])


def _serialize_department(dept: Department) -> Dict[str, Any]:
    return {
        "id": dept.id,
        "name": dept.name,
        "code": dept.code,
        "description": dept.description,
        "hod_name": dept.hod_name,
        "created_at": dept.created_at,
        "user_count": len(dept.users) if dept.users is not None else 0,
    }


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(db: Session = Depends(get_db)):
    """Public department listing for registration and filters."""
    depts = db.query(Department).order_by(Department.name.asc()).all()
    return [_serialize_department(d) for d in depts]


@router.post("/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    code_norm = payload.code.strip().upper()
    name_norm = payload.name.strip()
    if db.query(Department).filter((Department.code == code_norm) | (Department.name == name_norm)).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A department with this name or code already exists.",
        )
    dept = Department(
        name=name_norm,
        code=code_norm,
        description=payload.description.strip() if payload.description else None,
        hod_name=payload.hod_name.strip() if payload.hod_name else None,
    )
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return _serialize_department(dept)


@router.patch("/departments/{dept_id}", response_model=DepartmentOut)
def update_department(
    dept_id: int,
    payload: DepartmentUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    dept = db.get(Department, dept_id)
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
    if payload.name is not None:
        dept.name = payload.name.strip()
    if payload.code is not None:
        dept.code = payload.code.strip().upper()
    if payload.description is not None:
        dept.description = payload.description.strip() or None
    if payload.hod_name is not None:
        dept.hod_name = payload.hod_name.strip() or None
    db.commit()
    db.refresh(dept)
    return _serialize_department(dept)


@router.delete("/departments/{dept_id}")
def delete_department(
    dept_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    dept = db.get(Department, dept_id)
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
    db.delete(dept)
    db.commit()
    return {"message": f"Department '{dept.name}' deleted."}


@router.get("/settings")
def get_system_settings(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.key.asc()).all()
    data: Dict[str, str] = {}
    for r in rows:
        data[r.key] = r.value
    data["ai_configured"] = "true" if settings.GROQ_API_KEY else "false"
    data["ai_model"] = settings.GROQ_MODEL
    data["database_engine"] = "PostgreSQL" if "postgresql" in settings.DATABASE_URL else "SQLite"
    return data


@router.put("/settings")
def update_system_settings(
    payload: Dict[str, str],
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    readonly_keys = {"ai_configured", "ai_model", "database_engine"}
    for key, value in payload.items():
        if key in readonly_keys:
            continue
        clean_key = key.strip()[:80]
        if not clean_key:
            continue
        setting = db.query(SystemSetting).filter(SystemSetting.key == clean_key).first()
        if setting:
            setting.value = value.strip()
        else:
            db.add(SystemSetting(key=clean_key, value=value.strip()))
    db.commit()
    return {"message": "System settings updated successfully."}


@router.get("/public/overview")
def public_overview(db: Session = Depends(get_db)):
    """Aggregate public campus overview counts for the landing page (no private data)."""
    now_utc = datetime.now(timezone.utc)
    all_events = db.query(Event).all()
    upcoming_events = sum(1 for e in all_events if (ensure_utc(e.event_date) or now_utc) >= now_utc)
    return {
        "departments": db.query(Department).count(),
        "notices": db.query(Notice).filter(Notice.status == "Published").count(),
        "upcoming_events": upcoming_events,
        "academic_records": db.query(AcademicRecord).count(),
        "documents": db.query(Document).count(),
    }


@router.get("/dashboard/stats")
def dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Role-aware live dashboard statistics calculated directly from the database."""
    now_utc = datetime.now(timezone.utc)
    all_events = db.query(Event).all()
    upcoming_events = sum(1 for e in all_events if (ensure_utc(e.event_date) or now_utc) >= now_utc)
    unread_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .count()
    )

    if current_user.role == UserRole.ADMIN:
        pending_statuses = [
            ComplaintStatus.SUBMITTED,
            ComplaintStatus.UNDER_REVIEW,
            ComplaintStatus.ASSIGNED,
            ComplaintStatus.IN_PROGRESS,
        ]
        by_category: Dict[str, int] = {}
        for c in db.query(Complaint).all():
            by_category[c.category] = by_category.get(c.category, 0) + 1

        by_status: Dict[str, int] = {}
        for c in db.query(Complaint).all():
            st = c.status.value if hasattr(c.status, "value") else str(c.status)
            by_status[st] = by_status.get(st, 0) + 1

        return {
            "role": "admin",
            "total_students": db.query(User).filter(User.role == UserRole.STUDENT, User.is_active.is_(True)).count(),
            "total_faculty": db.query(User).filter(User.role == UserRole.FACULTY, User.is_active.is_(True)).count(),
            "total_departments": db.query(Department).count(),
            "total_notices": db.query(Notice).count(),
            "upcoming_events": upcoming_events,
            "total_events": len(all_events),
            "total_complaints": db.query(Complaint).count(),
            "pending_complaints": db.query(Complaint).filter(Complaint.status.in_(pending_statuses)).count(),
            "resolved_complaints": db.query(Complaint).filter(Complaint.status == ComplaintStatus.RESOLVED).count(),
            "total_documents": db.query(Document).count(),
            "unread_notifications": unread_notifications,
            "complaints_by_category": by_category,
            "complaints_by_status": by_status,
        }

    if current_user.role == UserRole.FACULTY:
        assigned = db.query(Complaint).filter(Complaint.assigned_to_id == current_user.id).all()
        pending_assigned = sum(
            1 for c in assigned if c.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.REJECTED)
        )
        resolved_assigned = sum(1 for c in assigned if c.status == ComplaintStatus.RESOLVED)
        return {
            "role": "faculty",
            "published_notices": db.query(Notice).filter(Notice.publisher_id == current_user.id).count(),
            "total_notices": db.query(Notice).count(),
            "upcoming_events": upcoming_events,
            "assigned_complaints": len(assigned),
            "pending_complaints": pending_assigned,
            "resolved_complaints": resolved_assigned,
            "academic_records": db.query(AcademicRecord).count(),
            "unread_notifications": unread_notifications,
        }

    # Student stats
    my_complaints = db.query(Complaint).filter(Complaint.student_id == current_user.id).all()
    open_cnt = sum(
        1 for c in my_complaints if c.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.REJECTED)
    )
    resolved_cnt = sum(1 for c in my_complaints if c.status == ComplaintStatus.RESOLVED)
    exam_count = db.query(AcademicRecord).filter(AcademicRecord.category == "Examination Schedule").count()
    return {
        "role": "student",
        "total_notices": db.query(Notice).filter(Notice.status == "Published").count(),
        "important_notices": db.query(Notice).filter(Notice.is_important.is_(True), Notice.status == "Published").count(),
        "upcoming_events": upcoming_events,
        "exam_reminders": exam_count,
        "my_complaints": len(my_complaints),
        "open_complaints": open_cnt,
        "resolved_complaints": resolved_cnt,
        "unread_notifications": unread_notifications,
    }


@router.get("/activity/recent")
def recent_activity(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    """Recent administrative activity feed derived from actual database records."""
    activities: List[Dict[str, Any]] = []
    for n in db.query(Notice).order_by(Notice.published_at.desc()).limit(4).all():
        activities.append({
            "type": "Notice",
            "title": n.title,
            "meta": f"{n.category} • {n.publisher.full_name if n.publisher else 'Admin'}",
            "timestamp": n.published_at,
        })
    for c in db.query(Complaint).order_by(Complaint.created_at.desc()).limit(4).all():
        st = c.status.value if hasattr(c.status, "value") else str(c.status)
        activities.append({
            "type": "Complaint",
            "title": f"{c.ticket_number}: {c.title}",
            "meta": f"{st} • {c.category}",
            "timestamp": c.created_at,
        })
    for e in db.query(Event).order_by(Event.created_at.desc()).limit(3).all():
        activities.append({
            "type": "Event",
            "title": e.title,
            "meta": f"{e.venue}",
            "timestamp": e.created_at,
        })
    activities.sort(key=lambda x: ensure_utc(x["timestamp"]) or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return activities[:8]
