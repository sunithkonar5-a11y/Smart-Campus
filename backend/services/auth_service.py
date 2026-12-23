"""Authentication service (register student, login, rate-limit, logout)."""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.models.department import Department
from backend.models.user import User, UserRole
from backend.schemas.auth import LoginRequest, RegisterRequest
from backend.security import (
    check_login_rate_limit,
    clear_failed_logins,
    create_access_token,
    hash_password,
    record_failed_login,
    verify_password,
)
from backend.services.notification_service import create_notification


def register_student(db: Session, payload: RegisterRequest) -> tuple[User, str]:
    """Register a new account. Always assigns UserRole.STUDENT (never faculty/admin)."""
    email_norm = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    roll_clean = payload.roll_number.strip().upper() if payload.roll_number else None
    if roll_clean and db.query(User).filter(User.roll_number == roll_clean).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This roll number is already registered.",
        )

    dept_id = payload.department_id
    if dept_id is not None and not db.get(Department, dept_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Selected department does not exist.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=email_norm,
        password_hash=hash_password(payload.password),
        role=UserRole.STUDENT,  # Hard-enforced server side
        department_id=dept_id,
        roll_number=roll_clean,
        semester=payload.semester,
        phone=payload.phone.strip() if payload.phone else None,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    create_notification(
        db,
        user_id=user.id,
        title="Welcome to SmartCampus",
        message="Your student account is ready. Explore official notices, exam schedules, events, and the AI assistant.",
        category="Welcome",
        link="dashboard.html",
    )

    token = create_access_token(user.id, user.role.value)
    return user, token


def authenticate_user(db: Session, payload: LoginRequest, client_ip: str) -> tuple[User, str]:
    email_norm = payload.email.strip().lower()
    rate_key = f"{client_ip}:{email_norm}"

    allowed, retry_after = check_login_rate_limit(rate_key)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed login attempts. Please try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(payload.password, user.password_hash):
        record_failed_login(rate_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Contact the administrator.",
        )

    clear_failed_logins(rate_key)
    token = create_access_token(user.id, user.role.value)
    return user, token
