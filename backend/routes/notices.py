"""Notices API routes."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import get_current_user, require_roles
from backend.models.notice import Notice
from backend.models.user import User, UserRole
from backend.schemas.notice import NoticeOut, NoticeUpdate
from backend.services.notice_service import create_notice_record, list_notices, serialize_notice
from backend.utils.file_validator import delete_upload_file, resolve_upload_path, save_validated_upload
from backend.utils.response_helpers import paginated_response

router = APIRouter(prefix="/api/notices", tags=["Notices"])


@router.get("")
def get_notices(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    department_id: Optional[int] = Query(default=None),
    important: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    items, total = list_notices(db, search, category, department_id, important, page, limit)
    return paginated_response([serialize_notice(n) for n in items], total, page, limit)


@router.get("/{notice_id}", response_model=NoticeOut)
def get_notice(
    notice_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    notice = db.get(Notice, notice_id)
    if not notice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notice not found.")
    return serialize_notice(notice)


@router.get("/{notice_id}/attachment")
def download_notice_attachment(
    notice_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    notice = db.get(Notice, notice_id)
    if not notice or not notice.attachment_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found.")
    path = resolve_upload_path(notice.attachment_path)
    if not path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment file missing.")
    return FileResponse(path, filename=notice.attachment_name or path.name)


@router.post("", response_model=NoticeOut, status_code=status.HTTP_201_CREATED)
async def create_notice(
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form("General"),
    department_id: Optional[str] = Form(None),
    is_important: bool = Form(False),
    status_value: str = Form("Published", alias="status"),
    attachment: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.FACULTY, UserRole.ADMIN])),
):
    if len(title.strip()) < 3 or len(description.strip()) < 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Title must be at least 3 characters and description at least 5 characters.",
        )

    dept_id = int(department_id) if department_id and department_id.strip().isdigit() else None
    att_name, att_path = None, None
    if attachment and attachment.filename:
        att_name, att_path, _, _ = await save_validated_upload(attachment, "notices")

    notice = create_notice_record(
        db=db,
        publisher=current_user,
        title=title,
        description=description,
        category=category,
        department_id=dept_id,
        is_important=is_important,
        status_value=status_value,
        attachment_name=att_name,
        attachment_path=att_path,
    )
    return serialize_notice(notice)


@router.patch("/{notice_id}", response_model=NoticeOut)
def update_notice(
    notice_id: int,
    payload: NoticeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.FACULTY, UserRole.ADMIN])),
):
    notice = db.get(Notice, notice_id)
    if not notice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notice not found.")
    if current_user.role == UserRole.FACULTY and notice.publisher_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Faculty members can only edit notices they published.",
        )
    if payload.title is not None:
        notice.title = payload.title.strip()
    if payload.description is not None:
        notice.description = payload.description.strip()
    if payload.category is not None:
        notice.category = payload.category.strip()
    if payload.department_id is not None:
        notice.department_id = payload.department_id
    if payload.is_important is not None:
        notice.is_important = payload.is_important
    if payload.status is not None:
        notice.status = payload.status.strip()

    db.commit()
    db.refresh(notice)
    return serialize_notice(notice)


@router.delete("/{notice_id}")
def delete_notice(
    notice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.FACULTY, UserRole.ADMIN])),
):
    notice = db.get(Notice, notice_id)
    if not notice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notice not found.")
    if current_user.role == UserRole.FACULTY and notice.publisher_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Faculty members can only delete notices they published.",
        )
    delete_upload_file(notice.attachment_path)
    db.delete(notice)
    db.commit()
    return {"message": "Notice deleted successfully."}
