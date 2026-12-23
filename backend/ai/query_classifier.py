"""Rule-based query classifier mapping student/staff questions to DB categories."""
from __future__ import annotations

import re

CATEGORY_PATTERNS = [
    ("complaint", r"\b(complaint|complaints|grievance|ticket|issue|status of my|my complaint|wifi issue|hostel issue|lab issue)\b"),
    ("examination", r"\b(exam|exams|examination|examinations|mid[- ]?sem|end[- ]?sem|test schedule|admit card|exam date|next exam|semester exam)\b"),
    ("holiday", r"\b(holiday|holidays|vacation|break|college closed|next holiday|recess|puja|diwali|christmas)\b"),
    ("placement", r"\b(placement|placements|recruitment|campus drive|interview|internship|job|company|tpo|hiring)\b"),
    ("event", r"\b(event|events|fest|workshop|seminar|hackathon|webinar|tech fest|cultural|program|competition|next event)\b"),
    ("academic_calendar", r"\b(academic calendar|calendar|semester|important date|academic|schedule|syllabus|term|session|department update)\b"),
    ("notice", r"\b(notice|notices|announcement|announcements|circular|update|updates|news|latest|important)\b"),
]

OFF_TOPIC_PATTERNS = re.compile(
    r"\b(weather|stock|crypto|bitcoin|recipe|cook|movie|cricket score|football score|joke|poem|write code|python script|javascript code|translate|capital of|president of|who won)\b",
    re.IGNORECASE,
)


def classify_query(question: str) -> str:
    """Classify a user's question into a SmartCampus structured database category."""
    text = (question or "").strip().lower()
    if not text:
        return "general"

    for category, pattern in CATEGORY_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return category

    if OFF_TOPIC_PATTERNS.search(text):
        return "off_topic"

    return "general"
