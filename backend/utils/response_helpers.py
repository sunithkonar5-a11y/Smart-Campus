"""Consistent API pagination and response helpers."""
from __future__ import annotations

from typing import Any, Dict, Sequence


def paginated_response(
    items: Sequence[Any],
    total: int,
    page: int,
    limit: int,
) -> Dict[str, Any]:
    pages = max(1, (total + limit - 1) // limit) if limit > 0 else 1
    return {
        "items": list(items),
        "total": total,
        "page": page,
        "limit": limit,
        "pages": pages,
    }


def message_response(message: str, **extra: Any) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"message": message}
    payload.update(extra)
    return payload
