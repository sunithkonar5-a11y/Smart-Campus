"""Password hashing (bcrypt), JWT token handling, and simple login rate limiting."""
from __future__ import annotations

import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any, Deque, Dict, Optional

import bcrypt
import jwt

from backend.config import settings

# In-memory sliding-window rate limiter keyed by (client_ip, email)
_rate_lock = threading.Lock()
_login_attempts: Dict[str, Deque[float]] = defaultdict(deque)

# Separate per-user sliding-window rate limiter for AI assistant requests.
_assistant_rate_lock = threading.Lock()
_assistant_requests: Dict[int, Deque[float]] = defaultdict(deque)

# Token revocation set (logout support for stateless JWTs)
_revoked_lock = threading.Lock()
_revoked_tokens: set[str] = set()


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def create_access_token(
    subject: str | int,
    role: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Generate a signed JWT access token."""
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT access token; raises jwt.PyJWTError if invalid."""
    with _revoked_lock:
        if token in _revoked_tokens:
            raise jwt.InvalidTokenError("Token has been revoked")
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


def revoke_token(token: str) -> None:
    """Mark a JWT as revoked on logout."""
    with _revoked_lock:
        _revoked_tokens.add(token)


def check_login_rate_limit(key: str) -> tuple[bool, int]:
    """Return (allowed, retry_after_seconds) for the given client key."""
    now = time.monotonic()
    window = settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
    base_max = settings.LOGIN_RATE_LIMIT_MAX_ATTEMPTS
    max_attempts = base_max * 3 if key.startswith("ip:") else base_max
    with _rate_lock:
        dq = _login_attempts[key]
        while dq and now - dq[0] > window:
            dq.popleft()
        if len(dq) >= max_attempts:
            retry_after = max(1, int(window - (now - dq[0])))
            return False, retry_after
        return True, 0


def reset_login_rate_limits() -> None:
    """Clear login rate limit counters (used by automated tests)."""
    with _rate_lock:
        _login_attempts.clear()


def record_failed_login(key: str) -> None:
    """Record a failed login attempt timestamp."""
    with _rate_lock:
        _login_attempts[key].append(time.monotonic())


def clear_failed_logins(key: str) -> None:
    """Clear failed login attempts after successful login."""
    with _rate_lock:
        _login_attempts.pop(key, None)


def check_assistant_rate_limit(user_id: int) -> tuple[bool, int]:
    """Allow at most ASSISTANT_RATE_LIMIT_MAX_REQUESTS per window for each user."""
    now = time.monotonic()
    window = settings.ASSISTANT_RATE_LIMIT_WINDOW_SECONDS
    max_requests = settings.ASSISTANT_RATE_LIMIT_MAX_REQUESTS
    with _assistant_rate_lock:
        timestamps = _assistant_requests[user_id]
        while timestamps and now - timestamps[0] > window:
            timestamps.popleft()
        if len(timestamps) >= max_requests:
            retry_after = max(1, int(window - (now - timestamps[0])))
            return False, retry_after
        timestamps.append(now)
        return True, 0


def reset_assistant_rate_limits() -> None:
    """Clear assistant rate limit counters (used by automated tests)."""
    with _assistant_rate_lock:
        _assistant_requests.clear()
