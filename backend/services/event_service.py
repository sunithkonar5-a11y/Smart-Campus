"""Event management service."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from backend.models.event import Event
from backend.models.user import User, UserRole
from backend.services.notification_service import notify_roles
from backend.utils.date_helpers import ensure_utc


def serialize_event(event: Event) -> Dict[str, Any]:
    now_utc = datetime.now(timezone.utc)
    ev_dt = ensure_utc(event.event_date) or now_utc
    return {
        "id": event.id,
        "title": event.title,
        "description": event.description,
        "category": event.category,
        "event_date": event.event_date,
        "end_date": event.end_date,
        "venue": event.venue,
        "organizer": event.organizer,
        "registration_link": event.registration_link,
        "is_featured": event.is_featured,
        "is_upcoming": ev_dt >= now_utc,
        "created_by_id": event.created_by_id,
        "created_by_name": event.creator.full_name if event.creator else "Administration",
        "attachment_name": event.attachment_name,
        "has_attachment": bool(event.attachment_path),
        "created_at": event.created_at,
        "updated_at": event.updated_at,
    }


def list_events(
    db: Session,
    search: Optional[str] = None,
    category: Optional[str] = None,
    scope: Optional[str] = None,  # upcoming | past | all
    page: int = 1,
    limit: int = 20,
):
    now_utc = datetime.now(timezone.utc)
    query = db.query(Event)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Event.title.ilike(pattern),
                Event.description.ilike(pattern),
                Event.venue.ilike(pattern),
            )
        )
    if category and category != "All":
        query = query.filter(Event.category == category)

    all_rows = query.order_by(Event.event_date.asc()).all()
    if scope == "upcoming":
        filtered = [e for e in all_rows if (ensure_utc(e.event_date) or now_utc) >= now_utc]
    elif scope == "past":
        filtered = [e for e in reversed(all_rows) if (ensure_utc(e.event_date) or now_utc) < now_utc]
    else:
        filtered = all_rows

    total = len(filtered)
    start = (page - 1) * limit
    return filtered[start : start + limit], total


def create_event_record(db: Session, creator: User, data: Dict[str, Any]) -> Event:
    event = Event(**data, created_by_id=creator.id)
    db.add(event)
    db.commit()
    db.refresh(event)

    notify_roles(
        db,
        roles=[UserRole.STUDENT, UserRole.FACULTY],
        title=f"Campus Event: {event.title}",
        message=f"{event.category} event scheduled at {event.venue}.",
        category="Event",
        link=f"event-details.html?id={event.id}",
        exclude_user_id=creator.id,
    )
    return event
