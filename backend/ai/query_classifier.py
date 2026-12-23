"""Strict question analyzer and classifier for SmartCampus AI Assistant."""
import re
from typing import Any, Dict, List

# Ordered from most specific operational/personal intent to general campus topics.
CATEGORY_PATTERNS = [
    (
        "profile",
        r"\b(my profile|my roll|roll number|roll no|my semester|which semester am i|my department|which department am i|my registered email|my email|my phone|who am i|my details|my account)\b",
    ),
    (
        "complaint",
        r"\b(complaint|complaints|complant|grievance|ticket|sc-[a-z0-9]{4,}|status of my|my complaint|my recent complaint|my latest complaint|still pending|been resolved|wifi issue|hostel issue|lab issue|fan issue|projector issue)\b",
    ),
    (
        "attendance",
        r"\b(attendance|attendence|present|absent|classes attended|attendance percentage|my attendance)\b",
    ),
    (
        "results",
        r"\b(marks|marksheet|exam marks|examination marks|internal marks|exam results?|examination results?|latest results?|my results?|scorecard|grade|grades|cgpa|sgpa)\b",
    ),
    (
        "timetable",
        r"\b(timetable|time table|next class|class schedule|my classes|class timing|routine|lecture room|which room)\b",
    ),
    (
        "library",
        r"\b(book|books|library|issued book|return my|due date|book available|availability|borrow|borrowed|copies available)\b",
    ),
    (
        "sports",
        r"\b(sport|sports|match|matches|tournament|cricket|football|badminton|basketball|volleyball|kabaddi|chess|athletics|who won|winner|winners|won the|match result|sports result)\b",
    ),
    (
        "faculty",
        r"\b(who teaches|teacher|teachers|professor|professors|faculty|instructor|lecturer|taught by)\b",
    ),
    (
        "departments",
        r"\b(which departments|what departments|list departments|all departments|departments available|departments|department list|hod|head of department)\b",
    ),
    (
        "courses",
        r"\b(which courses|what courses|my courses|my subjects|enrolled courses|course list|courses|credits|subject list|degrees|programs offered|programmes offered)\b",
    ),
    (
        "admin_stats",
        r"\b(how many students|student count|total students|students count|how many faculty|faculty count|total faculty|total notices|total complaints|how many complaints|platform stats|campus stats|summary stats)\b",
    ),
    (
        "college_info",
        r"\b(principal|pricipal|principel|prncpl|founder|founded|established|history|college name|full name|address|adress|addres|location|locaton|where is|located|campus size|acres|autonomy|autonomous|university|makaut|affiliated|affiliation|accreditation|naac|aicte|nba|ranking|nirf|contact|contct|phone|phn|number|helpline|call|admission cell|information centre|information center|email|website|b\.?\s?tech|m\.?\s?tech|lateral entry|mba|mca|bba|bca|diploma|branch|branches|intake|seats|highest package|package|salary|recruiter|recruiters|fee|fees|fee structure|infrastructure|academic calendar link|who runs)\b",
    ),
    (
        "examination",
        r"\b(exam|exams|examination|examinations|examnation|mid[- ]?sem|end[- ]?sem|test schedule|admit card|exam date|next exam|semester exam)\b",
    ),
    (
        "holiday",
        r"\b(holiday|holidays|holidy|vacation|break|college closed|next holiday|recess|puja|diwali|christmas)\b",
    ),
    (
        "placement",
        r"\b(placement|placements|placment|campus drive|interview|internship|job|tpo|hiring)\b",
    ),
    (
        "scholarship",
        r"\b(scholarship|scholarships|scolarship|scholership|svmcm)\b",
    ),
    (
        "event",
        r"\b(event|events|fest|workshop|seminar|hackathon|webinar|tech fest|cultural|program|competition|next event)\b",
    ),
    (
        "academic_calendar",
        r"\b(academic calendar|calender|calendar|semester|important date|academic|schedule|syllabus|term|session|department update)\b",
    ),
    (
        "notice",
        r"\b(notice|notices|announcement|announcements|circular|update|updates|news|latest|important)\b",
    ),
]

# Categories that strictly require the authenticated user's own identity / authorization.
PERSONAL_CATEGORIES = {"profile", "complaint", "attendance", "results", "timetable"}

# Categories that involve backend Python/SQL calculation.
CALCULATION_CATEGORIES = {"attendance", "results", "library", "admin_stats"}

# Categories whose own specialized retrieval already includes matching notices —
# generic words like "latest", "announcement", or "update" must NEVER also pull general notices!
EXCLUSIVE_NO_GENERIC_NOTICE = {
    "complaint", "sports", "attendance", "results", "timetable",
    "library", "placement", "scholarship", "examination", "holiday",
    "event", "departments", "faculty", "courses", "profile", "admin_stats", "college_info",
}

STRICT_OFF_TOPIC_PATTERNS = re.compile(
    r"\b(weather|stock|crypto|bitcoin|recipe|cook|movie|joke|poem|write\s+(?:\w+\s+)?code|write\s+a\s+(?:\w+\s+)?(?:script|program)|python script|javascript code|translate|capital of|president of|prime minister|fifa world cup|ipl score|nba score)\b",
    re.IGNORECASE,
)

UNSUPPORTED_PERSONAL_PATTERNS = re.compile(
    r"\b(my fee due|my fees due|my library fine|hostel fee per semester|my password|my salary)\b",
    re.IGNORECASE,
)

# Short ambiguous questions where the user didn't name what campus entity they mean.
AMBIGUOUS_STATUS_PATTERN = re.compile(
    r"^\s*(tell me about |what is |show |check )?(my |the )?(status|info|details|update|updates|record|records|anything new)\s*[?.!]*$",
    re.IGNORECASE,
)


def analyze_query(question: str) -> Dict[str, Any]:
    """
    Analyze a user question and return structured classification metadata:
    intent, categories, needs_personal_data, needs_calculation, needs_llm_synthesis,
    and clarification info if the question is ambiguous.
    """
    text = (question or "").strip()
    lower = text.lower()
    if not lower:
        return {
            "intent": "clarification",
            "categories": ["clarification"],
            "needs_personal_data": False,
            "needs_calculation": False,
            "needs_llm_synthesis": False,
            "clarification_question": "What campus information would you like to check (e.g., complaints, notices, exams, attendance, timetable, library, or sports results)?",
        }

    if STRICT_OFF_TOPIC_PATTERNS.search(lower):
        return {
            "intent": "off_topic",
            "categories": ["off_topic"],
            "needs_personal_data": False,
            "needs_calculation": False,
            "needs_llm_synthesis": False,
            "clarification_question": "",
        }

    if UNSUPPORTED_PERSONAL_PATTERNS.search(lower):
        return {
            "intent": "unsupported",
            "categories": ["unsupported"],
            "needs_personal_data": True,
            "needs_calculation": False,
            "needs_llm_synthesis": False,
            "clarification_question": "",
        }

    if AMBIGUOUS_STATUS_PATTERN.match(lower):
        return {
            "intent": "clarification",
            "categories": ["clarification"],
            "needs_personal_data": True,
            "needs_calculation": False,
            "needs_llm_synthesis": False,
            "clarification_question": "Could you clarify what you would like to check — your complaint status, attendance, examination results, issued books, or latest notices?",
        }

    has_sports_words = bool(
        re.search(r"\b(sport|sports|match|cricket|football|badminton|basketball|volleyball|kabaddi|chess|tournament|who won|winner)\b", lower)
    )
    has_marks_words = bool(
        re.search(r"\b(marks|marksheet|grade|grades|cgpa|sgpa|scorecard|exam results?|examination results?|latest results?|my results?)\b", lower)
    )
    has_profile_words = bool(
        re.search(r"\b(my profile|my roll|roll number|roll no|my semester|which semester am i|my department|which department am i|my registered email|my email|my phone|who am i|my details|my account)\b", lower)
    )
    has_explicit_combine = bool(re.search(r"\b(and|compare|vs|versus|both)\b", lower))
    has_explicit_general_notice = bool(re.search(r"\b(general notice|all notices|other notices)\b", lower))

    matched: List[str] = []
    for category, pattern in CATEGORY_PATTERNS:
        if category == "results" and has_sports_words:
            continue
        if category == "examination" and has_marks_words:
            continue
        if has_profile_words and category in ("college_info", "academic_calendar"):
            continue
        if category == "notice" and not has_explicit_general_notice:
            if any(m in EXCLUSIVE_NO_GENERIC_NOTICE for m in matched):
                continue
        if category == "timetable" and "attendance" in matched and not has_explicit_combine:
            continue
        if re.search(pattern, lower, re.IGNORECASE):
            matched.append(category)

    # If both "placement" / "scholarship" / "examination" AND "notice" appear, keep the specific category.
    if len(matched) > 1 and "notice" in matched and not has_explicit_general_notice:
        specific_present = any(m in EXCLUSIVE_NO_GENERIC_NOTICE for m in matched)
        if specific_present:
            matched = [m for m in matched if m != "notice"]

    if not matched:
        matched = ["general"]
    else:
        matched = matched[:2]

    needs_personal = any(c in PERSONAL_CATEGORIES for c in matched)
    if "library" in matched and any(w in lower for w in ("my book", "issued book", "return my", "due date", "borrowed")):
        needs_personal = True

    needs_calc = any(c in CALCULATION_CATEGORIES for c in matched)
    is_comparison = bool(re.search(r"\b(compare|difference|explain|summarize|summary|versus|vs|why)\b", lower))
    needs_llm = is_comparison or len(matched) > 1 or matched[0] in ("college_info", "general")

    return {
        "intent": matched[0],
        "categories": matched,
        "needs_personal_data": needs_personal,
        "needs_calculation": needs_calc,
        "needs_llm_synthesis": needs_llm,
        "clarification_question": "",
    }


def detect_matching_categories(question: str) -> List[str]:
    """Return matching category names for a question."""
    return analyze_query(question)["categories"]


def classify_query(question: str) -> str:
    """Return the primary category name for a question."""
    return detect_matching_categories(question)[0]
