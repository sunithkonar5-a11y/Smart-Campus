"""Authentication API routes."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import extract_token, get_current_user
from backend.models.user import User
from backend.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)
from backend.schemas.user import UserOut
from backend.security import revoke_token
from backend.services.auth_service import authenticate_user, register_student
from backend.services.user_service import serialize_user
from backend.utils.email_service import send_password_reset_notice

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    user, token = register_student(db, payload)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    user, token = authenticate_user(db, payload, client_ip)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@router.post("/logout")
def logout(
    token: Optional[str] = Depends(extract_token),
    _current_user: User = Depends(get_current_user),
):
    if token:
        revoke_token(token)
    return {"message": "You have been logged out successfully."}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    # Always return neutral response to prevent account enumeration
    email_norm = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_norm).first():
        send_password_reset_notice(email_norm)
    return {
        "message": (
            "If an account matches this email address, a password reset request has been logged. "
            "Please contact the IT Administrator if you need immediate access."
        )
    }
