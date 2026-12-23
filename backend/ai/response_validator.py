"""Deterministic response validator, relevance checks, and category-specific unavailable messages."""
import json
import re
from typing import Any, Dict, List, Set, Tuple

UNAVAILABLE_MESSAGE = "Sorry, this information is currently not available in SmartCampus."
OFF_TOPIC_MESSAGE = (
    "I can only answer verified campus-related questions about JIS College of Engineering "
    "(college info, sports results, notices, events, examinations, holidays, academic calendar, placements, library, timetable, attendance, results, and your complaints)."
)
DB_ERROR_MESSAGE = "A temporary database error occurred while retrieving your information. Please try again shortly."

# Category-specific honest unavailable responses (Outcome B).
CATEGORY_UNAVAILABLE_MESSAGES = {
    "sports": "Sorry, no verified sports match result is currently available in SmartCampus.",
    "complaint": "Sorry, no complaint record is currently available for your account in SmartCampus.",
    "attendance": "Sorry, no attendance record is currently available for your account in SmartCampus.",
    "results": "Sorry, no examination result record is currently available for your account in SmartCampus.",
    "timetable": "Sorry, no timetable entry is currently available for your account in SmartCampus.",
    "library": "Sorry, no matching library book record is currently available in SmartCampus.",
    "placement": "Sorry, no placement announcement is currently available in SmartCampus.",
    "scholarship": "Sorry, no scholarship information is currently available in SmartCampus.",
    "examination": "Sorry, no examination notice or schedule is currently available in SmartCampus.",
    "notice": "Sorry, no official notice is currently available in SmartCampus.",
    "event": "Sorry, no campus event record is currently available in SmartCampus.",
    "departments": "Sorry, no matching department record is currently available in SmartCampus.",
    "faculty": "Sorry, no matching faculty record is currently available in SmartCampus.",
    "courses": "Sorry, no matching course record is currently available in SmartCampus.",
}

# Allowed record types per category to enforce strict relevance validation before Groq / output.
CATEGORY_ALLOWED_RECORD_TYPES = {
    "sports": {"sports_result"},
    "complaint": {"complaint"},
    "profile": {"profile"},
    "attendance": {"attendance_summary", "attendance_course", "attendance_overview"},
    "results": {"result", "results_overview"},
    "timetable": {"timetable"},
    "departments": {"department"},
    "faculty": {"faculty", "faculty_member", "course"},
    "courses": {"courses", "course", "college_info"},
    "library": {"book", "book_issue", "college_info"},
    "notice": {"notice"},
    "examination": {"examination", "notice"},
    "placement": {"notice", "college_info"},
    "scholarship": {"notice", "college_info"},
    "event": {"event"},
    "holiday": {"holiday"},
    "academic_calendar": {"academic_record"},
    "college_info": {"college_info"},
    "admin_stats": {"admin_stats"},
}

FORBIDDEN_OUTPUT_PATTERNS = re.compile(
    r"(gsk_[A-Za-z0-9]{10,}|AIza[A-Za-z0-9_-]{15,}|SECRET_KEY|password_hash|Bearer\s+[A-Za-z0-9._-]{15,})",
    re.IGNORECASE,
)
MONTH_NAME_PATTERN = re.compile(
    r"\b(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\b",
    re.IGNORECASE,
)
TICKET_PATTERN = re.compile(r"\bSC-[A-Z0-9]{4,}\b", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"(?:\+?\d[\d\s-]{6,}\d)")
NUMBER_PATTERN = re.compile(r"\b\d+(?:\.\d+)?\b")
LIST_PREFIX_PATTERN = re.compile(r"^\s*\d+[.)]\s+", re.MULTILINE)


def get_unavailable_message(category: str) -> str:
    """Return a clear, category-specific unavailable message."""
    return CATEGORY_UNAVAILABLE_MESSAGES.get(category, UNAVAILABLE_MESSAGE)


def is_unavailable_answer(answer: str) -> bool:
    """Return True when the reply explicitly states information is unavailable."""
    cleaned = (answer or "").strip()
    low = cleaned.lower()
    if "not available in smartcampus" in low:
        return True
    if cleaned == UNAVAILABLE_MESSAGE:
        return True
    if cleaned in CATEGORY_UNAVAILABLE_MESSAGES.values():
        return True
    if low.startswith("sorry, no ") and "currently available" in low and "smartcampus" in low:
        return True
    return False


def filter_relevant_records(
    categories: List[str],
    records: List[Dict[str, Any]],
    sources: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Ensure only record types belonging to the classified category/categories proceed."""
    if not categories or "general" in categories:
        return records, sources

    allowed_types: Set[str] = set()
    for cat in categories:
        allowed_types.update(CATEGORY_ALLOWED_RECORD_TYPES.get(cat, set()))

    if not allowed_types:
        return records, sources

    kept_records: List[Dict[str, Any]] = []
    kept_sources: List[Dict[str, Any]] = []
    for idx in range(len(records)):
        rec = records[idx]
        if rec.get("type") in allowed_types:
            kept_records.append(rec)
            if idx < len(sources):
                kept_sources.append(sources[idx])
    return kept_records, kept_sources


def _extract_digits(text: str) -> str:
    return "".join(ch for ch in text if ch.isdigit())


def _is_grounded_in_records(answer: str, question: str, records: List[Dict[str, Any]]) -> bool:
    if FORBIDDEN_OUTPUT_PATTERNS.search(answer):
        return False

    records_text = json.dumps(records, default=str).lower()
    question_lower = question.lower()
    allowed_text = records_text + " " + question_lower
    records_digits = _extract_digits(records_text)

    for match in TICKET_PATTERN.findall(answer):
        if match.lower() not in records_text:
            return False

    for match in PHONE_PATTERN.findall(answer):
        digits = _extract_digits(match)
        if len(digits) >= 7 and digits not in records_digits:
            return False

    cleaned_for_numbers = LIST_PREFIX_PATTERN.sub("", answer)
    allowed_numbers: Set[str] = set(NUMBER_PATTERN.findall(allowed_text))
    record_count = len(records)

    for num_str in NUMBER_PATTERN.findall(cleaned_for_numbers):
        if num_str in allowed_numbers:
            continue
        if "." not in num_str:
            val = int(num_str)
            if 1 <= val <= max(record_count, 1):
                continue
        return False

    for month in MONTH_NAME_PATTERN.findall(answer):
        prefix = month.lower()[:3]
        if prefix not in allowed_text:
            return False

    return True


def is_answer_grounded(answer: str, question: str, records: List[Dict[str, Any]]) -> bool:
    cleaned = answer.strip()
    if not cleaned:
        return False
    return _is_grounded_in_records(cleaned, question, records)


def validate_and_finalize_response(
    answer: str,
    category: str,
    records: List[Dict[str, Any]],
) -> str:
    if category == "off_topic":
        return OFF_TOPIC_MESSAGE

    if not records:
        return get_unavailable_message(category)

    cleaned = answer.strip()
    if not cleaned:
        return get_unavailable_message(category)

    if FORBIDDEN_OUTPUT_PATTERNS.search(cleaned):
        return get_unavailable_message(category)

    return cleaned
