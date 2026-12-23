"""Email helper stub for password reset notifications (logs safely without leaking secrets)."""
from __future__ import annotations

import logging

logger = logging.getLogger("smartcampus.email")


def send_password_reset_notice(email: str) -> None:
    """Record a password reset request. Configure SMTP in production to send real emails."""
    logger.info("Password reset requested for account: %s", email)
