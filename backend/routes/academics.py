"""Academic information API routes."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import get_current_user, require_roles
from backend.models.academic import AcademicRecord
from backend.models.user import User, UserRole
from backend.schemas.academic import AcademicCreate, AcademicOut, AcademicUpdate
from backend.services.academic_service import list_academic_records, serialize_academic
from backend.utils.response_helpers import paginated_response

router = APIRouter(prefix="/api/academics", tags=["Academics"])


@router.get("")
def get_academics(
    category: Optional[str] = Query(default=None),
    department_id: Optional[int] = Query(default=None),
    semester: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    items, total = list_academic_records(db, category, department_id, semester, search, page, limit)
    return paginated_response([serialize_academic(r) for r in items], total, page, limit)


@router.post("", response_model=AcademicOut, status_code=status.HTTP_201_CREATED)
def create_academic(
    payload: AcademicCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.FACULTY, UserRole.ADMIN])),
):
    rec = AcademicRecord(**payload.model_dump(), created_by_id=current_user.id)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return serialize_academic(rec)


@router.patch("/{record_id}", response_model=AcademicOut)
def update_academic(
    record_id: int,
    payload: AcademicUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles([UserRole.FACULTY, UserRole.ADMIN])),
):
    rec = db.get(AcademicRecord, record_id)
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic record not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(rec, field, val)
    db.commit()
    db.refresh(rec)
    return serialize_academic(rec)


@router.delete("/{record_id}")
def delete_academic(
    record_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles([UserRole.FACULTY, UserRole.ADMIN])),
):
    rec = db.get(AcademicRecord, record_id)
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic record not found.")
    db.delete(rec)
    db.commit()
    return {"message": "Academic record deleted."}
