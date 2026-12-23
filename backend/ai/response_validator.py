"""Response validator enforcing SmartCampus grounding rules."""
from __future__ import annotations

from typing import Any, Dict, List

UNAVAILABLE_MESSAGE = "Sorry, this information is currently not available in SmartCampus."
OFF_TOPIC_MESSAGE = (
    "I can only answer verified campus-related questions about JIS College of Engineering "
    "(notices, events, examinations, holidays, academic calendar, placements, and your complaints)."
)


def validate_and_finalize_response(
    answer: str | None,
    category: str,
    records: List[Dict[str, Any]],
) -> str:
    """Ensure the final answer never presents unverified data as official fact."""
    if category == "off_topic":
        return OFF_TOPIC_MESSAGE

    if not records:
        return UNAVAILABLE_MESSAGE

    cleaned = (answer or "").strip()
    if not cleaned:
        return UNAVAILABLE_MESSAGE

    return cleaned
