"""Structured SQLAlchemy database retriever for the AI Campus Assistant."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Tuple

from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from backend.models.academic import AcademicRecord
from backend.models.complaint import Complaint
from backend.models.event import Event
from backend.models.notice import Notice
from backend.models.user import User, UserRole
from backend.utils.date_helpers import ensure_utc, format_readable_date


def _source_link(user: User, kind: str, item_id: int) -> str:
    role = user.role.value if isinstance(user.role, UserRole) else str(user.role)
    if kind == "notice":
        if role == "student":
            return f"notice-details.html?id={item_id}"
        return f"../{role}/notices.html"
    if kind == "event":
        if role == "student":
            return f"event-details.html?id={item_id}"
        return f"../{role}/events.html"
    if kind == "academic":
        return "academics.html" if role == "student" else f"../{role}/academics.html"
    if kind == "exam":
        return "exam-schedule.html" if role != "faculty" else "academics.html"
    if kind == "complaint":
        return f"complaint-details.html?id={item_id}"
    return "dashboard.html"


def retrieve_campus_data(
    db: Session,
    user: User,
    category: str,
    question: str,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Fetch verified records strictly from SmartCampus database respecting user role/privacy.
    Returns (context_records, source_references).
    """
    context: List[Dict[str, Any]] = []
    sources: List[Dict[str, Any]] = []
    today = date.today()
    now_utc = datetime.now(timezone.utc)
    q_lower = question.lower()

    if category == "off_topic":
        return context, sources

    if category == "complaint":
        query = db.query(Complaint)
        if user.role == UserRole.STUDENT:
            query = query.filter(Complaint.student_id == user.id)
        elif user.role == UserRole.FACULTY:
            query = query.filter(Complaint.assigned_to_id == user.id)
        # Admin may see recent complaints summary
        complaints = query.order_by(desc(Complaint.updated_at)).limit(8).all()
        for c in complaints:
            status_val = c.status.value if hasattr(c.status, "value") else str(c.status)
            context.append({
                "type": "complaint",
                "ticket": c.ticket_number,
                "title": c.title,
                "category": c.category,
                "status": status_val,
                "updated_at": format_readable_date(c.updated_at),
            })
            sources.append({
                "type": "Complaint",
                "id": c.id,
                "title": f"{c.ticket_number}: {c.title}",
                "meta": f"Status: {status_val}",
                "link": _source_link(user, "complaint", c.id),
            })
        return context, sources

    if category == "examination":
        exams = (
            db.query(AcademicRecord)
            .filter(AcademicRecord.category == "Examination Schedule")
            .order_by(AcademicRecord.event_date.asc().nullslast())
            .limit(8)
            .all()
        )
        # Also include exam notices
        exam_notices = (
            db.query(Notice)
            .filter(Notice.category == "Examination", Notice.status == "Published")
            .order_by(desc(Notice.published_at))
            .limit(5)
            .all()
        )
        for rec in exams:
            context.append({
                "type": "examination",
                "title": rec.title,
                "date": format_readable_date(rec.event_date),
                "time_slot": rec.time_slot or "Check notice",
                "venue": rec.venue or "Campus Exam Hall",
                "subject_code": rec.subject_code or "",
                "semester": rec.semester,
                "description": rec.description,
            })
            sources.append({
                "type": "Exam Schedule",
                "id": rec.id,
                "title": rec.title,
                "meta": format_readable_date(rec.event_date),
                "link": _source_link(user, "exam", rec.id),
            })
        for n in exam_notices:
            context.append({
                "type": "notice",
                "title": n.title,
                "category": n.category,
                "published_at": format_readable_date(n.published_at),
                "description": n.description[:350],
            })
            sources.append({
                "type": "Notice",
                "id": n.id,
                "title": n.title,
                "meta": f"Exam Notice • {format_readable_date(n.published_at)}",
                "link": _source_link(user, "notice", n.id),
            })
        return context, sources

    if category == "holiday":
        holidays = (
            db.query(AcademicRecord)
            .filter(AcademicRecord.category == "Holiday")
            .order_by(AcademicRecord.event_date.asc().nullslast())
            .limit(10)
            .all()
        )
        upcoming = [h for h in holidays if h.event_date and h.event_date >= today]
        chosen = upcoming if upcoming else holidays
        for h in chosen:
            context.append({
                "type": "holiday",
                "title": h.title,
                "date": format_readable_date(h.event_date),
                "end_date": format_readable_date(h.end_date) if h.end_date else None,
                "description": h.description,
            })
            sources.append({
                "type": "Holiday",
                "id": h.id,
                "title": h.title,
                "meta": format_readable_date(h.event_date),
                "link": _source_link(user, "academic", h.id),
            })
        return context, sources

    if category == "placement":
        notices = (
            db.query(Notice)
            .filter(Notice.category == "Placement", Notice.status == "Published")
            .order_by(desc(Notice.published_at))
            .limit(6)
            .all()
        )
        for n in notices:
            context.append({
                "type": "notice",
                "title": n.title,
                "category": n.category,
                "published_at": format_readable_date(n.published_at),
                "description": n.description[:400],
            })
            sources.append({
                "type": "Placement Notice",
                "id": n.id,
                "title": n.title,
                "meta": format_readable_date(n.published_at),
                "link": _source_link(user, "notice", n.id),
            })
        return context, sources

    if category == "event":
        events = db.query(Event).order_by(Event.event_date.asc()).all()
        upcoming = [e for e in events if (ensure_utc(e.event_date) or now_utc) >= now_utc]
        chosen = (upcoming if upcoming else events)[:6]
        for e in chosen:
            context.append({
                "type": "event",
                "title": e.title,
                "category": e.category,
                "date": format_readable_date(e.event_date),
                "venue": e.venue,
                "organizer": e.organizer or "JIS College of Engineering",
                "description": e.description[:350],
            })
            sources.append({
                "type": "Event",
                "id": e.id,
                "title": e.title,
                "meta": f"{format_readable_date(e.event_date)} • {e.venue}",
                "link": _source_link(user, "event", e.id),
            })
        return context, sources

    if category == "academic_calendar":
        records = (
            db.query(AcademicRecord)
            .filter(
                AcademicRecord.category.in_(
                    ["Academic Calendar", "Semester Info", "Important Date", "Department Update"]
                )
            )
            .order_by(AcademicRecord.event_date.asc().nullslast())
            .limit(10)
            .all()
        )
        for r in records:
            context.append({
                "type": "academic_record",
                "title": r.title,
                "category": r.category,
                "date": format_readable_date(r.event_date),
                "semester": r.semester,
                "description": r.description[:350],
            })
            sources.append({
                "type": r.category,
                "id": r.id,
                "title": r.title,
                "meta": format_readable_date(r.event_date),
                "link": _source_link(user, "academic", r.id),
            })
        return context, sources

    if category == "notice":
        query = db.query(Notice).filter(Notice.status == "Published")
        if "scholarship" in q_lower:
            query = query.filter(Notice.category == "Scholarship")
        elif "important" in q_lower:
            query = query.filter(Notice.is_important.is_(True))
        notices = query.order_by(desc(Notice.published_at)).limit(6).all()
        for n in notices:
            context.append({
                "type": "notice",
                "title": n.title,
                "category": n.category,
                "important": n.is_important,
                "published_at": format_readable_date(n.published_at),
                "description": n.description[:350],
            })
            sources.append({
                "type": "Notice",
                "id": n.id,
                "title": n.title,
                "meta": f"{n.category} • {format_readable_date(n.published_at)}",
                "link": _source_link(user, "notice", n.id),
            })
        return context, sources

    # General keyword fallback across notices, events, and academic records
    stopwords = {
        "what", "when", "where", "which", "who", "whom", "whose", "will", "with",
        "from", "have", "that", "this", "there", "their", "about", "please", "tell",
        "show", "give", "find", "info", "information", "details", "know", "need",
        "want", "does", "done", "next", "any", "are", "for", "the", "and",
    }
    keywords = [
        w.strip("?!.,;:") for w in q_lower.split()
        if len(w.strip("?!.,;:")) >= 4 and w.strip("?!.,;:") not in stopwords
    ]
    if keywords:
        notice_filters = [Notice.title.ilike(f"%{kw}%") | Notice.description.ilike(f"%{kw}%") for kw in keywords[:4]]
        for n in (
            db.query(Notice)
            .filter(Notice.status == "Published", or_(*notice_filters))
            .order_by(desc(Notice.published_at))
            .limit(3)
            .all()
        ):
            context.append({
                "type": "notice",
                "title": n.title,
                "category": n.category,
                "published_at": format_readable_date(n.published_at),
                "description": n.description[:300],
            })
            sources.append({
                "type": "Notice",
                "id": n.id,
                "title": n.title,
                "meta": format_readable_date(n.published_at),
                "link": _source_link(user, "notice", n.id),
            })

        event_filters = [Event.title.ilike(f"%{kw}%") | Event.description.ilike(f"%{kw}%") for kw in keywords[:4]]
        for e in (
            db.query(Event)
            .filter(or_(*event_filters))
            .order_by(Event.event_date.asc())
            .limit(3)
            .all()
        ):
            context.append({
                "type": "event",
                "title": e.title,
                "date": format_readable_date(e.event_date),
                "venue": e.venue,
                "description": e.description[:300],
            })
            sources.append({
                "type": "Event",
                "id": e.id,
                "title": e.title,
                "meta": format_readable_date(e.event_date),
                "link": _source_link(user, "event", e.id),
            })

        acad_filters = [
            AcademicRecord.title.ilike(f"%{kw}%") | AcademicRecord.description.ilike(f"%{kw}%")
            for kw in keywords[:4]
        ]
        for r in (
            db.query(AcademicRecord)
            .filter(or_(*acad_filters))
            .order_by(AcademicRecord.event_date.asc().nullslast())
            .limit(3)
            .all()
        ):
            context.append({
                "type": "academic_record",
                "title": r.title,
                "category": r.category,
                "date": format_readable_date(r.event_date),
                "description": r.description[:300],
            })
            sources.append({
                "type": r.category,
                "id": r.id,
                "title": r.title,
                "meta": format_readable_date(r.event_date),
                "link": _source_link(user, "academic", r.id),
            })

    return context, sources
