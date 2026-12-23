"""Date and timestamp formatting helpers."""
from __future__ import annotations

from datetime import date, datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def format_readable_date(value: date | datetime | None) -> str:
    if value is None:
        return "TBA"
    if isinstance(value, datetime):
        return value.strftime("%d %b %Y, %I:%M %p")
    return value.strftime("%d %b %Y")
