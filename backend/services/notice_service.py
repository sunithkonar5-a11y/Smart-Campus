"""Notice management service."""
from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from backend.models.notice import Notice
from backend.models.user import User, UserRole
from backend.services.notification_service import notify_roles


def serialize_notice(notice: Notice) -> Dict[str, Any]:
    return {
        "id": notice.id,
        "title": notice.title,
        "description": notice.description,
        "category": notice.category,
        "publisher_id": notice.publisher_id,
        "publisher_name": notice.publisher.full_name if notice.publisher else "Administration",
        "publisher_role": notice.publisher.role.value if notice.publisher else "admin",
        "department_id": notice.department_id,
        "department_name": notice.department.name if notice.department else "All Departments",
        "is_important": notice.is_important,
        "status": notice.status,
        "attachment_name": notice.attachment_name,
        "has_attachment": bool(notice.attachment_path),
        "published_at": notice.published_at,
        "updated_at": notice.updated_at,
    }


def list_notices(
    db: Session,
    search: Optional[str] = None,
    category: Optional[str] = None,
    department_id: Optional[int] = None,
    important_only: bool = False,
    page: int = 1,
    limit: int = 20,
):
    query = db.query(Notice)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(or_(Notice.title.ilike(pattern), Notice.description.ilike(pattern)))
    if category and category != "All":
        query = query.filter(Notice.category == category)
    if department_id:
        query = query.filter(or_(Notice.department_id == department_id, Notice.department_id.is_(None)))
    if important_only:
        query = query.filter(Notice.is_important.is_(True))

    total = query.count()
    items = (
        query.order_by(desc(Notice.is_important), desc(Notice.published_at))
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return items, total


def create_notice_record(
    db: Session,
    publisher: User,
    title: str,
    description: str,
    category: str,
    department_id: Optional[int],
    is_important: bool,
    status_value: str,
    attachment_name: Optional[str] = None,
    attachment_path: Optional[str] = None,
) -> Notice:
    notice = Notice(
        title=title.strip(),
        description=description.strip(),
        category=category.strip() or "General",
        publisher_id=publisher.id,
        department_id=department_id,
        is_important=is_important,
        status=status_value or "Published",
        attachment_name=attachment_name,
        attachment_path=attachment_path,
    )
    db.add(notice)
    db.commit()
    db.refresh(notice)

    if notice.is_important or notice.status == "Published":
        prefix = "Important Notice" if notice.is_important else "New Notice"
        notify_roles(
            db,
            roles=[UserRole.STUDENT, UserRole.FACULTY],
            title=f"{prefix}: {notice.title}",
            message=f"{notice.category} announcement published by {publisher.full_name}.",
            category="Notice",
            link=f"notice-details.html?id={notice.id}",
            exclude_user_id=publisher.id,
        )
    return notice
