"""Complaint management service with status history and assignment notifications."""
from __future__ import annotations

import uuid
from typing import Any, Dict, Optional

from fastapi import HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.models.complaint import Complaint, ComplaintStatus, ComplaintUpdate
from backend.models.user import User, UserRole
from backend.services.notification_service import create_notification, notify_roles


def serialize_complaint_update(upd: ComplaintUpdate) -> Dict[str, Any]:
    return {
        "id": upd.id,
        "complaint_id": upd.complaint_id,
        "updated_by_id": upd.updated_by_id,
        "updated_by_name": upd.updated_by.full_name if upd.updated_by else "System",
        "updated_by_role": upd.updated_by.role.value if upd.updated_by else "system",
        "status": upd.status,
        "comment": upd.comment,
        "created_at": upd.created_at,
    }


def serialize_complaint(complaint: Complaint, include_updates: bool = True) -> Dict[str, Any]:
    return {
        "id": complaint.id,
        "ticket_number": complaint.ticket_number,
        "title": complaint.title,
        "category": complaint.category,
        "description": complaint.description,
        "status": complaint.status,
        "priority": complaint.priority,
        "student_id": complaint.student_id,
        "student_name": complaint.student.full_name if complaint.student else None,
        "student_email": complaint.student.email if complaint.student else None,
        "assigned_to_id": complaint.assigned_to_id,
        "assigned_to_name": complaint.assigned_to.full_name if complaint.assigned_to else None,
        "attachment_name": complaint.attachment_name,
        "has_attachment": bool(complaint.attachment_path),
        "created_at": complaint.created_at,
        "updated_at": complaint.updated_at,
        "updates": [serialize_complaint_update(u) for u in complaint.updates] if include_updates else [],
    }


def can_view_complaint(user: User, complaint: Complaint) -> bool:
    if user.role == UserRole.ADMIN:
        return True
    if user.role == UserRole.FACULTY:
        return complaint.assigned_to_id == user.id
    return complaint.student_id == user.id


def submit_complaint(
    db: Session,
    student: User,
    title: str,
    category: str,
    description: str,
    priority: str = "Normal",
    attachment_name: Optional[str] = None,
    attachment_path: Optional[str] = None,
) -> Complaint:
    ticket = f"SC-{uuid.uuid4().hex[:6].upper()}"
    complaint = Complaint(
        ticket_number=ticket,
        title=title.strip(),
        category=category.strip(),
        description=description.strip(),
        status=ComplaintStatus.SUBMITTED,
        priority=priority.strip() or "Normal",
        student_id=student.id,
        attachment_name=attachment_name,
        attachment_path=attachment_path,
    )
    db.add(complaint)
    db.flush()

    initial_update = ComplaintUpdate(
        complaint_id=complaint.id,
        updated_by_id=student.id,
        status=ComplaintStatus.SUBMITTED.value,
        comment="Complaint submitted by student.",
    )
    db.add(initial_update)
    db.commit()
    db.refresh(complaint)

    notify_roles(
        db,
        roles=[UserRole.ADMIN],
        title=f"New Complaint: {ticket}",
        message=f"{student.full_name} submitted a {category} complaint: {title}",
        category="Complaint",
        link="complaints.html",
    )
    return complaint


def update_complaint_status(
    db: Session,
    complaint: Complaint,
    actor: User,
    new_status: ComplaintStatus,
    comment: Optional[str] = None,
) -> Complaint:
    complaint.status = new_status
    note = (comment or f"Status updated to {new_status.value}.").strip()
    db.add(
        ComplaintUpdate(
            complaint_id=complaint.id,
            updated_by_id=actor.id,
            status=new_status.value,
            comment=note,
        )
    )
    db.commit()
    db.refresh(complaint)

    create_notification(
        db,
        user_id=complaint.student_id,
        title=f"Complaint {complaint.ticket_number} Updated",
        message=f"Status changed to {new_status.value}: {note[:140]}",
        category="Complaint",
        link=f"complaint-details.html?id={complaint.id}",
    )
    return complaint


def assign_complaint(
    db: Session,
    complaint: Complaint,
    admin: User,
    assignee_id: int,
    comment: Optional[str] = None,
) -> Complaint:
    assignee = db.get(User, assignee_id)
    if not assignee or not assignee.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignee user not found.")
    if assignee.role not in (UserRole.FACULTY, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complaints can only be assigned to faculty or administrators.",
        )

    complaint.assigned_to_id = assignee.id
    complaint.status = ComplaintStatus.ASSIGNED
    note = (comment or f"Assigned to {assignee.full_name}.").strip()
    db.add(
        ComplaintUpdate(
            complaint_id=complaint.id,
            updated_by_id=admin.id,
            status=ComplaintStatus.ASSIGNED.value,
            comment=note,
        )
    )
    db.commit()
    db.refresh(complaint)

    create_notification(
        db,
        user_id=assignee.id,
        title=f"Complaint Assigned: {complaint.ticket_number}",
        message=f"You have been assigned '{complaint.title}' ({complaint.category}).",
        category="Complaint",
        link=f"complaint-details.html?id={complaint.id}",
    )
    create_notification(
        db,
        user_id=complaint.student_id,
        title=f"Complaint {complaint.ticket_number} Assigned",
        message=f"Your complaint has been assigned to {assignee.full_name}.",
        category="Complaint",
        link=f"complaint-details.html?id={complaint.id}",
    )
    return complaint


def list_permitted_complaints(
    db: Session,
    user: User,
    status_filter: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
):
    query = db.query(Complaint)
    if user.role == UserRole.STUDENT:
        query = query.filter(Complaint.student_id == user.id)
    elif user.role == UserRole.FACULTY:
        query = query.filter(Complaint.assigned_to_id == user.id)

    if status_filter and status_filter != "All":
        query = query.filter(Complaint.status == status_filter)
    if category and category != "All":
        query = query.filter(Complaint.category == category)
    if search:
        pat = f"%{search.strip()}%"
        query = query.filter(Complaint.title.ilike(pat) | Complaint.ticket_number.ilike(pat))

    total = query.count()
    items = (
        query.order_by(desc(Complaint.created_at))
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return items, total
