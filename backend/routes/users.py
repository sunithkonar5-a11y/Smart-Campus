"""Users API routes."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import get_current_user, require_roles
from backend.models.user import User, UserRole
from backend.schemas.user import (
    AdminUserCreate,
    AdminUserUpdate,
    UserOut,
    UserProfileUpdate,
)
from backend.services.user_service import (
    admin_create_user,
    admin_update_user,
    serialize_user,
    update_own_profile,
)
from backend.utils.response_helpers import paginated_response

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/me", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@router.patch("/me", response_model=UserOut)
def patch_profile(
    payload: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    updated = update_own_profile(db, current_user, payload)
    return serialize_user(updated)


@router.get("/staff")
def list_assignable_staff(
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles([UserRole.ADMIN])),
):
    staff = (
        db.query(User)
        .filter(User.is_active.is_(True), User.role.in_([UserRole.FACULTY, UserRole.ADMIN]))
        .order_by(User.full_name.asc())
        .all()
    )
    return [serialize_user(u) for u in staff]


@router.get("")
def list_users(
    role: Optional[str] = Query(default=None),
    department_id: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    query = db.query(User)
    if role and role != "All":
        query = query.filter(User.role == role)
    if department_id:
        query = query.filter(User.department_id == department_id)
    if search:
        pat = f"%{search.strip()}%"
        query = query.filter(
            or_(User.full_name.ilike(pat), User.email.ilike(pat), User.roll_number.ilike(pat))
        )
    total = query.count()
    items = (
        query.order_by(User.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return paginated_response([serialize_user(u) for u in items], total, page, limit)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminUserCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    user = admin_create_user(db, payload)
    return serialize_user(user)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if target.id == admin.id and payload.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own administrator account.",
        )
    updated = admin_update_user(db, target, payload)
    return serialize_user(updated)


@router.delete("/{user_id}")
def delete_or_deactivate_user(
    user_id: int,
    hard: bool = Query(default=False),
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if target.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete or deactivate your own account.",
        )
    if hard:
        db.delete(target)
        db.commit()
        return {"message": f"User '{target.full_name}' deleted permanently."}
    target.is_active = False
    db.commit()
    return {"message": f"User '{target.full_name}' has been deactivated."}
