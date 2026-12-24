"""Authentication service (register student, login, rate-limit, safe transactions)."""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models.department import Department
from backend.models.user import User, UserRole
from backend.schemas.auth import (
    AdminRegisterRequest,
    FacultyRegisterRequest,
    LoginRequest,
    RegisterRequest,
)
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
    email_norm = str(payload.email).strip().lower()
    if db.query(User).filter(func.lower(User.email) == email_norm).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    roll_clean = payload.roll_number.strip().upper() if payload.roll_number else None
    if roll_clean and db.query(User).filter(func.upper(User.roll_number) == roll_clean).first():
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
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address or roll number already exists.",
        )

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


def _register_privileged_account(
    db: Session,
    payload: FacultyRegisterRequest,
    role: UserRole,
    default_designation: str,
    welcome_title: str,
    welcome_message: str,
) -> tuple[User, str]:
    """Create a faculty or admin account directly (no invite code required)."""
    email_norm = str(payload.email).strip().lower()
    if db.query(User).filter(func.lower(User.email) == email_norm).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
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
        role=role,
        department_id=dept_id,
        designation=payload.designation.strip() if payload.designation else default_designation,
        phone=payload.phone.strip() if payload.phone else None,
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
            detail="An account with this email address already exists.",
        )

    create_notification(
        db,
        user_id=user.id,
        title=welcome_title,
        message=welcome_message,
        category="Welcome",
        link="dashboard.html",
    )

    token = create_access_token(user.id, user.role.value)
    return user, token


def register_faculty_with_invite(db: Session, payload: FacultyRegisterRequest) -> tuple[User, str]:
    """Register a faculty account directly with name, email, phone, and password."""
    return _register_privileged_account(
        db=db,
        payload=payload,
        role=UserRole.FACULTY,
        default_designation="Faculty Member",
        welcome_title="Welcome to SmartCampus Faculty Portal",
        welcome_message="Your faculty account is ready. You can publish authorized notices and manage assigned complaints.",
    )


def register_admin_account(db: Session, payload: AdminRegisterRequest) -> tuple[User, str]:
    """Register an administrator account directly with name, email, phone, and password."""
    return _register_privileged_account(
        db=db,
        payload=payload,
        role=UserRole.ADMIN,
        default_designation="Campus Administrator",
        welcome_title="Welcome to SmartCampus Admin Portal",
        welcome_message="Your administrator account is ready. Manage users, notices, events, complaints, and campus data.",
    )


def authenticate_user(db: Session, payload: LoginRequest, client_ip: str) -> tuple[User, str]:
    """Authenticate any active user (student, faculty, admin) with case-insensitive email lookup."""
    email_norm = str(payload.email).strip().lower()
    rate_key = f"{client_ip}:{email_norm}"
    ip_rate_key = f"ip:{client_ip}"

    allowed, retry_after = check_login_rate_limit(rate_key)
    ip_allowed, ip_retry_after = check_login_rate_limit(ip_rate_key)
    if not allowed or not ip_allowed:
        wait = max(retry_after, ip_retry_after)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed login attempts. Please try again in {wait} seconds.",
            headers={"Retry-After": str(wait)},
        )

    user = db.query(User).filter(func.lower(User.email) == email_norm).first()
    if not user or not verify_password(payload.password, user.password_hash):
        record_failed_login(rate_key)
        record_failed_login(ip_rate_key)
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
