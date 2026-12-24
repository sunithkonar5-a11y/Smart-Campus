"""User serialization and management service."""
from __future__ import annotations

from typing import Dict, Any

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models.department import Department
from backend.models.user import User, UserRole
from backend.schemas.user import AdminUserCreate, AdminUserUpdate, UserProfileUpdate
from backend.security import hash_password, verify_password


def serialize_user(user: User) -> Dict[str, Any]:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "department_id": user.department_id,
        "department_name": user.department.name if user.department else None,
        "department_code": user.department.code if user.department else None,
        "roll_number": user.roll_number,
        "semester": user.semester,
        "phone": user.phone,
        "designation": user.designation,
        "is_active": user.is_active,
        "created_at": user.created_at,
    }


def _validate_department(db: Session, department_id: int | None) -> None:
    if department_id is not None and not db.get(Department, department_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Selected department does not exist.",
        )


def update_own_profile(db: Session, user: User, payload: UserProfileUpdate) -> User:
    if payload.department_id is not None:
        _validate_department(db, payload.department_id)
        user.department_id = payload.department_id
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        user.phone = payload.phone.strip() or None
    if payload.semester is not None and user.role == UserRole.STUDENT:
        user.semester = payload.semester

    if payload.new_password:
        if not payload.current_password or not verify_password(payload.current_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )
        user.password_hash = hash_password(payload.new_password)

    db.commit()
    db.refresh(user)
    return user


def admin_create_user(db: Session, payload: AdminUserCreate) -> User:
    email_norm = str(payload.email).strip().lower()
    if db.query(User).filter(func.lower(User.email) == email_norm).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    if payload.roll_number:
        roll_clean = payload.roll_number.strip().upper()
        if db.query(User).filter(func.upper(User.roll_number) == roll_clean).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this roll number already exists.",
            )
    else:
        roll_clean = None

    _validate_department(db, payload.department_id)

    user = User(
        full_name=payload.full_name.strip(),
        email=email_norm,
        password_hash=hash_password(payload.password),
        role=payload.role,
        department_id=payload.department_id,
        roll_number=roll_clean,
        semester=payload.semester,
        phone=payload.phone.strip() if payload.phone else None,
        designation=payload.designation.strip() if payload.designation else None,
        is_active=True,
    )
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or roll number already exists.",
        )
    return user


def admin_update_user(db: Session, target: User, payload: AdminUserUpdate) -> User:
    if payload.department_id is not None:
        _validate_department(db, payload.department_id)
        target.department_id = payload.department_id
    if payload.full_name is not None:
        target.full_name = payload.full_name.strip()
    if payload.role is not None:
        target.role = payload.role
    if payload.roll_number is not None:
        roll_clean = payload.roll_number.strip().upper() or None
        if roll_clean and roll_clean != target.roll_number:
            if db.query(User).filter(User.roll_number == roll_clean, User.id != target.id).first():
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Roll number already in use.")
        target.roll_number = roll_clean
    if payload.semester is not None:
        target.semester = payload.semester
    if payload.phone is not None:
        target.phone = payload.phone.strip() or None
    if payload.designation is not None:
        target.designation = payload.designation.strip() or None
    if payload.is_active is not None:
        target.is_active = payload.is_active
    if payload.password:
        target.password_hash = hash_password(payload.password)

    db.commit()
    db.refresh(target)
    return target
