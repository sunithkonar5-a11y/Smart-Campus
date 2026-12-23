"""Academic information management service."""
from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.models.academic import AcademicRecord


def serialize_academic(rec: AcademicRecord) -> Dict[str, Any]:
    return {
        "id": rec.id,
        "title": rec.title,
        "category": rec.category,
        "description": rec.description,
        "department_id": rec.department_id,
        "department_name": rec.department.name if rec.department else "All Departments",
        "department_code": rec.department.code if rec.department else "ALL",
        "semester": rec.semester,
        "academic_year": rec.academic_year,
        "event_date": rec.event_date,
        "end_date": rec.end_date,
        "subject_code": rec.subject_code,
        "time_slot": rec.time_slot,
        "venue": rec.venue,
        "created_by_name": rec.created_by.full_name if rec.created_by else "Academic Cell",
        "created_at": rec.created_at,
        "updated_at": rec.updated_at,
    }


def list_academic_records(
    db: Session,
    category: Optional[str] = None,
    department_id: Optional[int] = None,
    semester: Optional[int] = None,
    search: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
):
    query = db.query(AcademicRecord)
    if category and category != "All":
        query = query.filter(AcademicRecord.category == category)
    if department_id:
        query = query.filter(
            or_(AcademicRecord.department_id == department_id, AcademicRecord.department_id.is_(None))
        )
    if semester:
        query = query.filter(or_(AcademicRecord.semester == semester, AcademicRecord.semester.is_(None)))
    if search:
        pat = f"%{search.strip()}%"
        query = query.filter(
            or_(
                AcademicRecord.title.ilike(pat),
                AcademicRecord.description.ilike(pat),
                AcademicRecord.subject_code.ilike(pat),
            )
        )
    total = query.count()
    items = (
        query.order_by(AcademicRecord.event_date.asc().nullslast(), AcademicRecord.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return items, total
