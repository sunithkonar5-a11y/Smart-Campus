"""Complaints API routes with strict ownership & role-based access control."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import get_current_user, require_roles
from backend.models.complaint import Complaint, ComplaintStatus, ComplaintUpdate
from backend.models.user import User, UserRole
from backend.schemas.complaint import (
    ComplaintAssignRequest,
    ComplaintOut,
    ComplaintProgressCreate,
    ComplaintStatusUpdate,
)
from backend.services.complaint_service import (
    assign_complaint,
    can_view_complaint,
    list_permitted_complaints,
    serialize_complaint,
    submit_complaint,
    update_complaint_status,
)
from backend.services.notification_service import create_notification
from backend.utils.file_validator import resolve_upload_path, save_validated_upload
from backend.utils.response_helpers import paginated_response

router = APIRouter(prefix="/api/complaints", tags=["Complaints"])


@router.get("")
def get_complaints(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    category: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = list_permitted_complaints(db, current_user, status_filter, category, search, page, limit)
    return paginated_response(
        [serialize_complaint(c, include_updates=False) for c in items], total, page, limit
    )


@router.post("", response_model=ComplaintOut, status_code=status.HTTP_201_CREATED)
async def create_complaint(
    title: str = Form(...),
    category: str = Form(...),
    description: str = Form(...),
    priority: str = Form("Normal"),
    attachment: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.STUDENT])),
):
    if len(title.strip()) < 3 or len(description.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a descriptive title (3+ chars) and complaint details (10+ chars).",
        )
    att_name, att_path = None, None
    if attachment and attachment.filename:
        att_name, att_path, _, _ = await save_validated_upload(attachment, "complaints")

    complaint = submit_complaint(
        db=db,
        student=current_user,
        title=title,
        category=category,
        description=description,
        priority=priority,
        attachment_name=att_name,
        attachment_path=att_path,
    )
    return serialize_complaint(complaint)


@router.get("/{complaint_id}", response_model=ComplaintOut)
def get_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found.")
    if not can_view_complaint(current_user, complaint):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this complaint.",
        )
    return serialize_complaint(complaint, include_updates=True)


@router.get("/{complaint_id}/attachment")
def download_complaint_attachment(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    complaint = db.get(Complaint, complaint_id)
    if not complaint or not complaint.attachment_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found.")
    if not can_view_complaint(current_user, complaint):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    path = resolve_upload_path(complaint.attachment_path)
    if not path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment file missing.")
    return FileResponse(path, filename=complaint.attachment_name or path.name)


@router.patch("/{complaint_id}/status", response_model=ComplaintOut)
def change_status(
    complaint_id: int,
    payload: ComplaintStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.FACULTY, UserRole.ADMIN])),
):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found.")
    if current_user.role == UserRole.FACULTY and complaint.assigned_to_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update complaints assigned to you.",
        )
    updated = update_complaint_status(db, complaint, current_user, payload.status, payload.comment)
    return serialize_complaint(updated)


@router.post("/{complaint_id}/updates", response_model=ComplaintOut)
def add_progress_update(
    complaint_id: int,
    payload: ComplaintProgressCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found.")
    if not can_view_complaint(current_user, complaint):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to comment on this complaint.",
        )

    status_label = complaint.status.value
    if payload.status is not None and current_user.role in (UserRole.FACULTY, UserRole.ADMIN):
        complaint.status = payload.status
        status_label = payload.status.value

    db.add(
        ComplaintUpdate(
            complaint_id=complaint.id,
            updated_by_id=current_user.id,
            status=status_label,
            comment=payload.comment.strip(),
        )
    )
    db.commit()
    db.refresh(complaint)

    if current_user.id != complaint.student_id:
        create_notification(
            db,
            user_id=complaint.student_id,
            title=f"Progress Update: {complaint.ticket_number}",
            message=f"{current_user.full_name} commented: {payload.comment[:120]}",
            category="Complaint",
            link=f"complaint-details.html?id={complaint.id}",
        )
    elif complaint.assigned_to_id:
        create_notification(
            db,
            user_id=complaint.assigned_to_id,
            title=f"Student Reply: {complaint.ticket_number}",
            message=f"{current_user.full_name} replied: {payload.comment[:120]}",
            category="Complaint",
            link=f"complaint-details.html?id={complaint.id}",
        )
    return serialize_complaint(complaint)


@router.post("/{complaint_id}/assign", response_model=ComplaintOut)
def assign_complaint_route(
    complaint_id: int,
    payload: ComplaintAssignRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found.")
    updated = assign_complaint(db, complaint, admin, payload.assigned_to_id, payload.comment)
    return serialize_complaint(updated)
