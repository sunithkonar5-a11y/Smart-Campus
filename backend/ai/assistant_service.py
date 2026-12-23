"""Orchestrator for SmartCampus AI Assistant (strict relevance, DB-first, optional Groq)."""
import json
import logging
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from backend.ai.data_retriever import retrieve_for_categories
from backend.ai.groq_client import generate_groq_response
from backend.ai.prompt_templates import SYSTEM_INSTRUCTIONS, build_user_prompt
from backend.ai.query_classifier import analyze_query
from backend.ai.response_validator import (
    DB_ERROR_MESSAGE,
    OFF_TOPIC_MESSAGE,
    filter_relevant_records,
    get_unavailable_message,
    is_answer_grounded,
    is_unavailable_answer,
    validate_and_finalize_response,
)
from backend.models.assistant_chat import AssistantChat
from backend.models.lms import DATA_SOURCE_SYNTHETIC_DEMO
from backend.models.user import User

logger = logging.getLogger("smartcampus.ai.assistant")

SYNTHETIC_DEMO_NOTICE = (
    "\n\n[Note: This response includes synthetic demonstration records — "
    "not verified real JIS College of Engineering data.]"
)

# Exact factual single-category intents answered deterministically from SQL/Python (no LLM guesswork).
DB_FIRST_SINGLE_CATEGORIES = {
    "complaint",
    "sports",
    "attendance",
    "results",
    "timetable",
    "library",
    "departments",
    "faculty",
    "profile",
    "admin_stats",
    "notice",
    "examination",
    "placement",
    "scholarship",
    "event",
    "holiday",
    "academic_calendar",
}


def _has_synthetic_records(records: List[Dict[str, Any]]) -> bool:
    for record in records:
        if record.get("data_source") == DATA_SOURCE_SYNTHETIC_DEMO:
            return True
    return False


def _format_record_line(record: Dict[str, Any]) -> str:
    rtype = record.get("type")

    if rtype == "profile":
        return (
            "Your profile: " + str(record.get("full_name", ""))
            + " (" + str(record.get("role", "")).title() + ")"
            + " | Email: " + str(record.get("email", ""))
            + " | Department: " + str(record.get("department", ""))
            + " | Roll No: " + str(record.get("roll_number", ""))
            + " | Semester: " + str(record.get("semester", ""))
            + " | Phone: " + str(record.get("phone", ""))
        )

    if rtype == "complaint":
        base = (
            "• " + record["ticket"] + " — " + record["title"]
            + " (" + record["category"] + "): Status is " + record["status"]
            + " | Submitted " + record["submitted_at"]
            + " | Assigned to: " + record["assigned_to"]
        )
        latest = record.get("latest_update")
        if latest:
            base += (
                "\n  Latest update (" + latest["date"] + " by " + latest["updated_by"] + "): "
                + "[" + latest["status"] + "] " + latest["comment"]
            )
        return base

    if rtype == "college_info":
        return "• " + record["topic"] + ": " + record["details"]

    if rtype == "sports_result":
        return "• " + record["game"] + " (" + record["match_date"] + "): " + record["result"]

    if rtype == "department":
        return "• " + record["name"] + " (" + record["code"] + ") — HOD: " + record["hod_name"]

    if rtype in ("course", "courses", "faculty"):
        return (
            "• " + record["code"] + " — " + record["title"]
            + " (Semester " + str(record["semester"]) + ", Faculty: " + record["faculty"] + ")."
        )

    if rtype == "faculty_member":
        return "• " + record["name"] + " — " + record["designation"] + " (" + record["department"] + ")."

    if rtype == "timetable":
        end_part = " - " + record["end_time"] if record.get("end_time") else ""
        return (
            "• " + record["day"] + " " + record["start_time"] + end_part
            + ": " + record["course_code"] + " (" + record["course_title"] + ") in Room " + record["room"] + "."
        )

    if rtype == "attendance_summary":
        return (
            "Your overall attendance is " + str(record["overall_percentage"]) + "% "
            + "(" + str(record["present"] + record["late"]) + " of " + str(record["total_classes"])
            + " classes attended: " + str(record["present"]) + " Present, "
            + str(record["late"]) + " Late, " + str(record["absent"]) + " Absent)."
        )

    if rtype == "attendance_course":
        return (
            "• " + record["course_code"] + " — " + record["course_title"] + ": "
            + str(record["percentage"]) + "% (" + str(record["present"] + record["late"])
            + "/" + str(record["total_classes"]) + ")."
        )

    if rtype == "attendance_overview":
        return "There are " + str(record["total_records"]) + " attendance records visible to your role."

    if rtype == "result":
        return (
            "• " + record["course_code"] + " — " + record["course_title"]
            + ": Internal " + str(record["internal_marks"])
            + ", Exam " + str(record["exam_marks"])
            + ", Total " + str(record["total_marks"]) + "."
        )

    if rtype == "results_overview":
        return "There are " + str(record["total_result_records"]) + " examination result records visible to your role."

    if rtype == "book_issue":
        return "• Issued book: " + record["book_title"] + " (Issued " + record["issue_date"] + ", Due " + record["due_date"] + ")."

    if rtype == "book":
        return (
            "• " + record["title"] + " — " + str(record["available_copies"])
            + " of " + str(record["total_copies"]) + " copies available (" + record["status"] + ")."
        )

    if rtype == "admin_stats":
        return (
            "Campus Summary — Students: " + str(record["total_students"])
            + ", Faculty: " + str(record["total_faculty"])
            + ", Departments: " + str(record["total_departments"])
            + ", Notices: " + str(record["total_notices"])
            + ", Complaints: " + str(record["total_complaints"])
            + " (" + str(record["pending_complaints"]) + " pending)"
            + ", Courses: " + str(record["total_courses"])
            + ", Books: " + str(record["total_books"]) + "."
        )

    if rtype == "examination":
        code = " [" + record["subject_code"] + "]" if record.get("subject_code") else ""
        return "• " + record["title"] + code + " — " + record["date"] + " (" + record["time_slot"] + ") at " + record["venue"] + "."

    if rtype == "holiday":
        span = " to " + record["end_date"] if record.get("end_date") else ""
        return "• " + record["title"] + " — " + record["date"] + span + "."

    if rtype == "event":
        return "• " + record["title"] + " (" + record["category"] + ") — " + record["date"] + " at " + record["venue"] + "."

    if rtype == "notice":
        imp = " [Important]" if record.get("important") else ""
        return "• " + record["title"] + imp + " — " + record["category"] + " (" + record["published_at"] + ")."

    if rtype == "academic_record":
        sem = " (Semester " + str(record["semester"]) + ")" if record.get("semester") else ""
        return "• " + record["title"] + sem + " — " + record["date"] + " [" + record["category"] + "]."

    return "• " + str(record.get("title") or record.get("topic") or "Record found")


def _format_complaint_response(records: List[Dict[str, Any]]) -> str:
    if not records:
        return get_unavailable_message("complaint")
    if len(records) == 1:
        return "Here is the status of your complaint:\n" + _format_record_line(records[0])
    lines = [f"You have {len(records)} complaints visible to your account:"]
    for r in records:
        lines.append(_format_record_line(r))
    sample_ticket = records[0]["ticket"]
    lines.append(
        f'\nWhich complaint would you like more details about? You can ask, for example: "What happened to {sample_ticket}?"'
    )
    return "\n".join(lines)


def _format_verified_db_fallback(category: str, records: List[Dict[str, Any]]) -> str:
    if not records:
        return get_unavailable_message(category)
    if category == "complaint":
        return _format_complaint_response(records)

    headers = {
        "college_info": "Here is the verified college information from SmartCampus:",
        "sports": "Here are the verified sports match results from SmartCampus:",
        "departments": "Here are the matching department details from SmartCampus:",
        "faculty": "Here are the faculty details from SmartCampus:",
        "courses": "Here are the course and program details from SmartCampus:",
        "timetable": "Here is the class timetable recorded in SmartCampus:",
        "results": "Here are the examination marks recorded in SmartCampus:",
        "library": "Here is the library information from SmartCampus:",
        "examination": "Here are the examination records from SmartCampus:",
        "holiday": "Here are the holidays recorded in SmartCampus:",
        "event": "Here are the campus events listed in SmartCampus:",
        "placement": "Here is the latest placement information from SmartCampus:",
        "scholarship": "Here is the scholarship information from SmartCampus:",
        "academic_calendar": "Here are the academic calendar records from SmartCampus:",
        "notice": "Here are the latest official notices on SmartCampus:",
    }

    lines: List[str] = []
    if category in headers:
        lines.append(headers[category])
    elif category not in ("profile", "attendance", "admin_stats"):
        lines.append("Here is the verified information found in SmartCampus:")

    for record in records[:8]:
        lines.append(_format_record_line(record))

    return "\n".join(lines)


def ask_campus_assistant(db: Session, user: User, question: str) -> AssistantChat:
    """
    Execute the 5-outcome SmartCampus AI pipeline:
      A. Relevant data found -> DB-first exact reply (or grounded Groq synthesis)
      B. Relevant category, no rows -> Category-specific unavailable message
      C. Ambiguous question -> One concise clarification question
      D. Outside campus domain -> Polite policy refusal
      E. Technical DB error -> Safe error response (never disguised as unavailable)
    """
    cleaned_question = question.strip()
    analysis = analyze_query(cleaned_question)
    categories = analysis["categories"]
    category = categories[0]
    sources: List[Dict[str, Any]] = []
    mode = "verified_db"

    # Outcome D: Outside supported campus domain
    if category == "off_topic":
        answer = OFF_TOPIC_MESSAGE
        mode = "policy_guard"
    # Outcome C: Ambiguous question
    elif category == "clarification":
        answer = analysis["clarification_question"]
        mode = "clarification"
    # Outcome B (explicitly unsupported personal fields)
    elif category == "unsupported":
        answer = get_unavailable_message(category)
        mode = "verified_db"
    else:
        # Outcome E: Safe database error handling
        try:
            raw_records, raw_sources = retrieve_for_categories(db, user, categories, cleaned_question)
            records, sources = filter_relevant_records(categories, raw_records, raw_sources)
        except Exception as exc:
            logger.exception("Database retrieval failed for category=%s: %s", categories, exc)
            records, sources = [], []
            answer = DB_ERROR_MESSAGE
            mode = "error"
        else:
            # Outcome B: No relevant records exist in the intended category
            if not records:
                if len(categories) > 1:
                    answer = "Sorry, no matching records are currently available in SmartCampus for your question."
                else:
                    answer = get_unavailable_message(category)
                sources = []
                mode = "verified_db"
            # Outcome A (DB-first deterministic factual answers)
            elif len(categories) == 1 and category in DB_FIRST_SINGLE_CATEGORIES and not analysis["needs_llm_synthesis"]:
                answer = validate_and_finalize_response(
                    _format_verified_db_fallback(category, records), category, records
                )
                mode = "verified_db"
            # Outcome A (Groq synthesis for comparisons, explanations, multi-category, or open-ended college info)
            else:
                category_label = ", ".join(categories)
                fallback_category = category if len(categories) == 1 else "mixed"
                user_prompt = build_user_prompt(cleaned_question, category_label, records)
                groq_answer = generate_groq_response(SYSTEM_INSTRUCTIONS, user_prompt)
                if (
                    groq_answer
                    and not is_unavailable_answer(groq_answer)
                    and is_answer_grounded(groq_answer, cleaned_question, records)
                ):
                    answer = validate_and_finalize_response(groq_answer, category, records)
                    mode = "groq_verified"
                else:
                    fallback_text = _format_verified_db_fallback(fallback_category, records)
                    answer = validate_and_finalize_response(fallback_text, category, records)
                    mode = "verified_db"

            if mode != "error" and _has_synthetic_records(records) and "synthetic" not in answer.lower() and "demo" not in answer.lower():
                answer = answer + SYNTHETIC_DEMO_NOTICE

    if is_unavailable_answer(answer) or mode in ("policy_guard", "clarification", "error"):
        sources = []

    chat = AssistantChat(
        user_id=user.id,
        question=cleaned_question,
        answer=answer,
        category=category,
        sources_json=json.dumps(sources),
        mode=mode,
    )
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


def serialize_chat(chat: AssistantChat) -> Dict[str, Any]:
    sources: List[Dict[str, Any]] = []
    raw_sources = chat.sources_json
    if isinstance(raw_sources, str) and raw_sources:
        try:
            sources = json.loads(raw_sources)
        except (ValueError, TypeError):
            sources = []
    return {
        "id": chat.id,
        "question": chat.question,
        "answer": chat.answer,
        "category": chat.category,
        "sources": sources,
        "mode": chat.mode,
        "created_at": chat.created_at,
    }
