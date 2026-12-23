"""Notification creation and management service."""
from __future__ import annotations

from typing import Iterable, List, Optional

from sqlalchemy.orm import Session

from backend.models.notification import Notification
from backend.models.user import User, UserRole


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    category: str = "General",
    link: Optional[str] = None,
    commit: bool = True,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title[:200],
        message=message,
        category=category[:50],
        link=link,
    )
    db.add(notif)
    if commit:
        db.commit()
        db.refresh(notif)
    return notif


def notify_roles(
    db: Session,
    roles: Iterable[UserRole],
    title: str,
    message: str,
    category: str = "General",
    link: Optional[str] = None,
    exclude_user_id: Optional[int] = None,
) -> int:
    """Create notifications for all active users matching the specified roles."""
    query = db.query(User.id).filter(User.is_active.is_(True), User.role.in_(list(roles)))
    if exclude_user_id is not None:
        query = query.filter(User.id != exclude_user_id)
    user_ids: List[int] = [row[0] for row in query.all()]
    for uid in user_ids:
        db.add(
            Notification(
                user_id=uid,
                title=title[:200],
                message=message,
                category=category[:50],
                link=link,
            )
        )
    if user_ids:
        db.commit()
    return len(user_ids)
