"""Orchestrator for the SmartCampus AI Assistant workflow."""
from __future__ import annotations

import json
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from backend.ai.data_retriever import retrieve_campus_data
from backend.ai.gemini_client import generate_gemini_response
from backend.ai.prompt_templates import build_assistant_prompt
from backend.ai.query_classifier import classify_query
from backend.ai.response_validator import (
    OFF_TOPIC_MESSAGE,
    UNAVAILABLE_MESSAGE,
    validate_and_finalize_response,
)
from backend.models.assistant_chat import AssistantChat
from backend.models.user import User


def _format_verified_db_fallback(category: str, records: List[Dict[str, Any]]) -> str:
    """Build a crisp, strictly factual response directly from retrieved DB records."""
    if not records:
        return UNAVAILABLE_MESSAGE

    lines: List[str] = []
    if category == "complaint":
        lines.append("Here is the latest status of the complaints visible to your account:")
        for r in records[:5]:
            lines.append(
                f"• {r['ticket']} — {r['title']} ({r['category']}): Status is {r['status']} (Updated {r['updated_at']})."
            )
    elif category == "examination":
        exams = [r for r in records if r["type"] == "examination"]
        notices = [r for r in records if r["type"] == "notice"]
        if exams:
            lines.append("Here are the scheduled examinations from SmartCampus:")
            for r in exams[:5]:
                code = f" [{r['subject_code']}]" if r.get("subject_code") else ""
                lines.append(
                    f"• {r['title']}{code} — {r['date']} ({r['time_slot']}) at {r['venue']}."
                )
        if notices:
            lines.append("Related examination notices:")
            for n in notices[:3]:
                lines.append(f"• {n['title']} (Published {n['published_at']}).")
    elif category == "holiday":
        lines.append("Here are the upcoming holidays recorded in SmartCampus:")
        for r in records[:6]:
            span = f" to {r['end_date']}" if r.get("end_date") else ""
            lines.append(f"• {r['title']} — {r['date']}{span}.")
    elif category == "event":
        lines.append("Here are the campus events listed in SmartCampus:")
        for r in records[:5]:
            lines.append(f"• {r['title']} ({r['category']}) — {r['date']} at {r['venue']}.")
    elif category == "placement":
        lines.append("Here are the latest placement notices in SmartCampus:")
        for r in records[:5]:
            lines.append(f"• {r['title']} (Published {r['published_at']}): {r['description'][:140]}...")
    elif category == "academic_calendar":
        lines.append("Here are the verified academic calendar updates from SmartCampus:")
        for r in records[:6]:
            sem = f" (Semester {r['semester']})" if r.get("semester") else ""
            lines.append(f"• {r['title']}{sem} — {r['date']} [{r['category']}].")
    elif category == "notice":
        lines.append("Here are the latest official notices published on SmartCampus:")
        for r in records[:5]:
            imp = " [Important]" if r.get("important") else ""
            lines.append(f"• {r['title']}{imp} — {r['category']} ({r['published_at']}).")
    else:
        lines.append("Here is the verified information I found in SmartCampus:")
        for r in records[:5]:
            meta = r.get("date") or r.get("published_at") or ""
            meta_str = f" — {meta}" if meta else ""
            lines.append(f"• {r['title']}{meta_str}.")

    return "\n".join(lines)


def ask_campus_assistant(db: Session, user: User, question: str) -> AssistantChat:
    """Run the 8-step verified AI Campus Assistant pipeline and store chat history."""
    cleaned_question = question.strip()
    category = classify_query(cleaned_question)

    if category == "off_topic":
        answer = OFF_TOPIC_MESSAGE
        sources: List[Dict[str, Any]] = []
        mode = "policy_guard"
    else:
        records, sources = retrieve_campus_data(db, user, category, cleaned_question)
        if not records:
            answer = UNAVAILABLE_MESSAGE
            mode = "verified_db"
        else:
            prompt = build_assistant_prompt(cleaned_question, category, records)
            gemini_answer = generate_gemini_response(prompt)
            if gemini_answer:
                answer = validate_and_finalize_response(gemini_answer, category, records)
                mode = "gemini_verified"
            else:
                answer = validate_and_finalize_response(
                    _format_verified_db_fallback(category, records),
                    category,
                    records,
                )
                mode = "verified_db"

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
    if chat.sources_json:
        try:
            sources = json.loads(chat.sources_json)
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
