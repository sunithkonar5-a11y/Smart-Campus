"""Strict category-scoped SQLAlchemy retriever (never falls back to unrelated tables)."""
import re
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.models.academic import AcademicRecord
from backend.models.campus_info import CollegeInfo, SportsResult
from backend.models.complaint import Complaint, ComplaintStatus
from backend.models.department import Department
from backend.models.event import Event
from backend.models.lms import (
    Attendance,
    Book,
    BookIssue,
    Course,
    DATA_SOURCE_VERIFIED_COLLEGE,
    DATA_SOURCE_VERIFIED_OPERATIONAL,
    Enrollment,
    Result,
    TimetableSlot,
)
from backend.models.notice import Notice
from backend.models.user import User, UserRole
from backend.routes.lms import calculate_attendance_summary
from backend.utils.date_helpers import ensure_utc, format_readable_date

TICKET_LOOKUP_RE = re.compile(r"\b(SC-[A-Z0-9]{4,})\b", re.IGNORECASE)

STOPWORDS = {
    "what", "when", "where", "which", "who", "whom", "whose", "will", "with",
    "from", "have", "that", "this", "there", "their", "about", "please", "tell",
    "show", "give", "find", "info", "information", "details", "know", "need",
    "want", "does", "done", "next", "any", "are", "for", "the", "and", "college",
    "jisce", "jis", "campus", "result", "results", "match", "matches", "game",
    "won", "winner", "winners", "sports", "sport", "topic", "topics", "name",
    "also", "can", "you", "how", "much", "many", "available", "book", "books",
    "library", "subject", "subjects", "course", "courses", "class", "classes",
    "teacher", "teaches", "teach", "issued", "return", "should", "department",
    "departments", "list", "all", "new", "latest", "recent", "update", "updates",
    "lab", "hod", "head", "currently",
}

COLLEGE_INFO_KEYWORD_MAP = [
    (["principal", "pricipal", "principel", "prncpl", "head of college", "head of institute"], ["Principal"]),
    (["founder", "started by", "who founded", "founded"], ["Founder", "Established"]),
    (["established", "when was", "year"], ["Established"]),
    (["college name", "full name", "short name", "jisce"], ["College name"]),
    (["address", "adress", "addres", "location", "locaton", "where is", "located", "kalyani", "pin", "pincode"], ["Address", "Campus"]),
    (["acre", "acres", "green campus", "campus size", "area"], ["Campus"]),
    (["autonom", "ugc"], ["Autonomy"]),
    (["university", "makaut", "affiliat"], ["University"]),
    (["accredit", "naac", "aicte", "nba"], ["Accreditation"]),
    (["rank", "ranking", "nirf"], ["Ranking"]),
    (["contact", "contct", "phone", "phn", "number", "call", "helpline", "mobile", "telephone"], ["Information centre", "Admission cell"]),
    (["information centre", "information center"], ["Information centre"]),
    (["admission cell", "admission number", "admission phone"], ["Admission cell"]),
    (["admission email", "admission mail"], ["Admission email"]),
    (["email", "mail"], ["Email", "Admission email"]),
    (["website", "site", "url", "portal"], ["Website"]),
    (["lateral"], ["B.Tech lateral entry", "B.Tech (intake)"]),
    (["b.tech", "btech", "intake", "seats", "cse", "aiml", "ece", "cst", "biomedical", "agricultural", "civil"], ["B.Tech (intake)", "B.Tech lateral entry"]),
    (["m.tech", "mtech", "vlsi", "embedded", "power system"], ["M.Tech"]),
    (["mba", "mca", "postgraduate"], ["Other PG", "M.Tech"]),
    (["bba", "bca", "undergraduate", "digital marketing", "hospital management"], ["Other UG"]),
    (["diploma"], ["Diploma"]),
    (["branch", "branches", "programme", "programmes"], ["B.Tech (intake)", "B.Tech lateral entry", "M.Tech", "Other PG", "Other UG", "Diploma"]),
    (["highest package", "package", "salary", "lpa", "ctc"], ["Highest package shown on website"]),
    (["recruiter", "recruiters", "company", "companies"], ["Recruiters"]),
    (["fee", "fees", "tuition", "cost"], ["Fee structure"]),
    (["scholarship", "scholarships", "scolarship", "scholership"], ["Scholarships"]),
    (["infrastructure", "facility", "facilities", "building"], ["Infrastructure"]),
    (["calendar", "calender"], ["Academic calendar"]),
]

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _build_source_link(user: User, kind: str, item_id: int) -> str:
    role = user.role.value if isinstance(user.role, UserRole) else str(user.role)
    if kind == "notice":
        return f"notice-details.html?id={item_id}" if role == "student" else f"../{role}/notices.html"
    if kind == "event":
        return f"event-details.html?id={item_id}" if role == "student" else f"../{role}/events.html"
    if kind == "academic":
        return "academics.html" if role == "student" else f"../{role}/academics.html"
    if kind == "exam":
        return "exam-schedule.html" if role != "faculty" else "academics.html"
    if kind == "complaint":
        return f"complaint-details.html?id={item_id}" if role != "admin" else "complaints.html"
    if kind == "college_info":
        return "college-info.html" if role == "admin" else "assistant.html"
    if kind == "sports":
        return "sports-results.html" if role == "admin" else "assistant.html"
    if kind == "department":
        return "departments.html" if role == "admin" else "academics.html"
    if kind in ("course", "courses", "faculty"):
        return "courses.html" if role == "admin" else "academics.html"
    if kind == "timetable":
        return "timetables.html" if role == "admin" else "academics.html"
    if kind in ("book", "book_issue"):
        return "books.html" if role == "admin" else "assistant.html"
    if kind == "profile":
        return "settings.html" if role == "admin" else "profile.html"
    return "dashboard.html"


def _extract_keywords(question_lower: str) -> List[str]:
    words: List[str] = []
    for raw_word in question_lower.split():
        cleaned = raw_word.strip("?!.,;:()[]\"'")
        if len(cleaned) >= 2 and cleaned not in STOPWORDS and cleaned not in words:
            words.append(cleaned)
    return words


def _retrieve_profile(user: User) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    record: Dict[str, Any] = {
        "type": "profile",
        "full_name": user.full_name,
        "role": user.role.value if isinstance(user.role, UserRole) else str(user.role),
        "email": user.email,
        "department": user.department.name if user.department else "Not set",
        "roll_number": user.roll_number or "Not set",
        "semester": user.semester if user.semester is not None else "Not set",
        "phone": user.phone or "Not set",
        "designation": user.designation or "",
        "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL,
    }
    source = {
        "type": "Profile",
        "id": user.id,
        "title": user.full_name,
        "meta": "Your account details",
        "link": _build_source_link(user, "profile", user.id),
    }
    return [record], [source]


def _retrieve_complaints(
    db: Session,
    user: User,
    question: str,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    query = db.query(Complaint)
    if user.role == UserRole.STUDENT:
        query = query.filter(Complaint.student_id == user.id)
    elif user.role == UserRole.FACULTY:
        query = query.filter(Complaint.assigned_to_id == user.id)

    ticket_match = TICKET_LOOKUP_RE.search(question)
    if ticket_match:
        query = query.filter(Complaint.ticket_number == ticket_match.group(1).upper())

    q_lower = question.lower()
    all_permitted = query.order_by(Complaint.created_at.desc(), Complaint.id.desc()).all()
    if not all_permitted:
        return [], []

    chosen = all_permitted
    if "resolved" in q_lower and "has my complaint" not in q_lower:
        resolved_only = [c for c in all_permitted if c.status == ComplaintStatus.RESOLVED]
        if resolved_only:
            chosen = resolved_only
    elif "pending" in q_lower:
        pending_only = [
            c for c in all_permitted if c.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.REJECTED)
        ]
        if pending_only:
            chosen = pending_only

    if not ticket_match and "all my complaint" not in q_lower and "recent complaints" not in q_lower:
        complaint_noise = {
            "my", "complaint", "complaints", "status", "pending", "resolved",
            "submitted", "submit", "happened", "still", "last", "why", "has",
            "been", "check", "view", "list", "show", "get", "tell", "about",
            "was", "were", "did", "does", "current", "currently",
        }
        keywords = [
            w for w in _extract_keywords(q_lower)
            if len(w) >= 3 and w not in complaint_noise
        ]
        if keywords:
            narrowed = []
            for c in chosen:
                haystack = (c.title + " " + c.category + " " + c.description).lower()
                if any(kw in haystack for kw in keywords):
                    narrowed.append(c)
            if narrowed:
                chosen = narrowed

    # Singular "latest complaint" / "recent complaint" returns 1; plural "complaints" lists up to 6.
    wants_single = any(
        p in q_lower for p in ("latest complaint", "recent complaint", "last update on my complaint")
    ) and "complaints" not in q_lower
    if wants_single and not ticket_match:
        chosen = chosen[:1]
    else:
        chosen = chosen[:6]

    context: List[Dict[str, Any]] = []
    sources: List[Dict[str, Any]] = []
    for c in chosen:
        status_val = c.status.value if hasattr(c.status, "value") else str(c.status)
        update_entries: List[Dict[str, Any]] = []
        for u in c.updates[-4:]:
            updater_name = u.updated_by.full_name if u.updated_by else "SmartCampus"
            update_entries.append({
                "status": u.status,
                "comment": u.comment,
                "updated_by": updater_name,
                "date": format_readable_date(u.created_at),
            })
        latest_update = update_entries[-1] if update_entries else None
        context.append({
            "type": "complaint",
            "ticket": c.ticket_number,
            "title": c.title,
            "category": c.category,
            "status": status_val,
            "priority": c.priority,
            "assigned_to": c.assigned_to.full_name if c.assigned_to else "Not assigned yet",
            "submitted_at": format_readable_date(c.created_at),
            "updated_at": format_readable_date(c.updated_at),
            "latest_update": latest_update,
            "updates": update_entries,
            "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL,
        })
        sources.append({
            "type": "Complaint",
            "id": c.id,
            "title": f"{c.ticket_number}: {c.title}",
            "meta": f"Status: {status_val}",
            "link": _build_source_link(user, "complaint", c.id),
        })
    return context, sources


def _retrieve_college_info(db: Session, user: User, question_lower: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    matched_topics: List[str] = []
    for phrases, topics in COLLEGE_INFO_KEYWORD_MAP:
        for phrase in phrases:
            if phrase in question_lower:
                for topic_name in topics:
                    if topic_name not in matched_topics:
                        matched_topics.append(topic_name)

    rows: List[CollegeInfo] = []
    if matched_topics:
        rows = db.query(CollegeInfo).filter(CollegeInfo.topic.in_(matched_topics)).order_by(CollegeInfo.topic.asc()).all()

    if not rows:
        keywords = [w for w in _extract_keywords(question_lower) if len(w) >= 3]
        if keywords:
            filters = []
            for kw in keywords[:4]:
                pat = "%" + kw + "%"
                filters.append(CollegeInfo.topic.ilike(pat))
                filters.append(CollegeInfo.details.ilike(pat))
            rows = db.query(CollegeInfo).filter(or_(*filters)).order_by(CollegeInfo.topic.asc()).limit(6).all()

    context: List[Dict[str, Any]] = []
    sources: List[Dict[str, Any]] = []
    for row in rows:
        context.append({"type": "college_info", "topic": row.topic, "details": row.details, "data_source": DATA_SOURCE_VERIFIED_COLLEGE})
        sources.append({"type": "College Info", "id": row.id, "title": row.topic, "meta": "Verified College Fact", "link": _build_source_link(user, "college_info", row.id)})
    return context, sources


def _retrieve_sports_results(db: Session, user: User, question_lower: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Retrieve strictly from sports_results — NEVER fall back to notices or events."""
    keywords = [w for w in _extract_keywords(question_lower) if len(w) >= 3]
    rows: List[SportsResult] = []
    if keywords:
        filters = []
        for kw in keywords[:4]:
            pat = "%" + kw + "%"
            filters.append(SportsResult.game.ilike(pat))
            filters.append(SportsResult.result.ilike(pat))
        rows = db.query(SportsResult).filter(or_(*filters)).order_by(SportsResult.match_date.desc(), SportsResult.id.desc()).limit(5).all()

    if not rows:
        # For broad sports questions ("latest sports match", "who won"), return newest completed matches.
        if any(p in question_lower for p in ("latest", "recent", "who won", "sports result", "match result", "winner")) or not keywords:
            rows = db.query(SportsResult).order_by(SportsResult.match_date.desc(), SportsResult.id.desc()).limit(5).all()

    context: List[Dict[str, Any]] = []
    sources: List[Dict[str, Any]] = []
    for row in rows:
        date_text = format_readable_date(row.match_date)
        context.append({"type": "sports_result", "game": row.game, "result": row.result, "match_date": date_text, "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
        sources.append({"type": "Sports Result", "id": row.id, "title": row.game, "meta": date_text, "link": _build_source_link(user, "sports", row.id)})
    return context, sources


def _retrieve_departments(db: Session, user: User, question_lower: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Filter strictly to the named department when asked (e.g. 'Who is the IT HOD?')."""
    all_depts = db.query(Department).order_by(Department.name.asc()).all()
    if not all_depts:
        return [], []

    chosen: List[Department] = []
    for d in all_depts:
        code_re = r"\b" + re.escape(d.code.lower()) + r"\b"
        if re.search(code_re, question_lower) or d.name.lower() in question_lower:
            chosen.append(d)

    if not chosen:
        chosen = all_depts

    context: List[Dict[str, Any]] = []
    sources: List[Dict[str, Any]] = []
    for d in chosen:
        context.append({"type": "department", "name": d.name, "code": d.code, "hod_name": d.hod_name or "Not listed", "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
        sources.append({"type": "Department", "id": d.id, "title": f"{d.name} ({d.code})", "meta": d.hod_name or "Department", "link": _build_source_link(user, "department", d.id)})
    return context, sources


def _retrieve_courses_or_faculty(db: Session, user: User, question_lower: str, kind: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    query = db.query(Course).filter(Course.is_active.is_(True))
    if user.role == UserRole.STUDENT:
        enrolled_ids = [e.course_id for e in db.query(Enrollment).filter(Enrollment.student_id == user.id).all()]
        if enrolled_ids:
            query = query.filter(Course.id.in_(enrolled_ids))
        elif any(p in question_lower for p in ("my subject", "my course", "who teaches my")):
            return [], []
    elif user.role == UserRole.FACULTY:
        query = query.filter(Course.faculty_id == user.id)

    keywords = [w for w in _extract_keywords(question_lower) if len(w) >= 3]
    if keywords:
        filters = []
        for kw in keywords[:4]:
            pat = "%" + kw + "%"
            filters.append(Course.title.ilike(pat))
            filters.append(Course.code.ilike(pat))
        matched = query.filter(or_(*filters)).limit(6).all()
        courses = matched if matched else query.limit(6).all()
    else:
        courses = query.limit(6).all()

    context: List[Dict[str, Any]] = []
    sources: List[Dict[str, Any]] = []
    for c in courses:
        fac_name = c.faculty.full_name if c.faculty else "Unassigned"
        context.append({"type": kind, "code": c.code, "title": c.title, "faculty": fac_name, "semester": c.semester, "credits": c.credits, "data_source": c.data_source})
        sources.append({"type": "Faculty" if kind == "faculty" else "Course", "id": c.id, "title": f"{c.code}: {c.title}", "meta": f"{fac_name} • {c.data_source}", "link": _build_source_link(user, kind, c.id)})

    if not context and kind == "courses":
        program_topics = ["B.Tech (intake)", "B.Tech lateral entry", "M.Tech", "Other PG", "Other UG", "Diploma"]
        for row in db.query(CollegeInfo).filter(CollegeInfo.topic.in_(program_topics)).all():
            context.append({"type": "college_info", "topic": row.topic, "details": row.details, "data_source": DATA_SOURCE_VERIFIED_COLLEGE})
            sources.append({"type": "College Info", "id": row.id, "title": row.topic, "meta": "Verified College Fact", "link": _build_source_link(user, "college_info", row.id)})
    elif not context and kind == "faculty":
        for fac in db.query(User).filter(User.role == UserRole.FACULTY, User.is_active.is_(True)).order_by(User.full_name.asc()).limit(6).all():
            dept_name = fac.department.name if fac.department else "JIS College of Engineering"
            context.append({"type": "faculty_member", "name": fac.full_name, "designation": fac.designation or "Faculty", "department": dept_name, "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": "Faculty", "id": fac.id, "title": fac.full_name, "meta": dept_name, "link": _build_source_link(user, "faculty", fac.id)})

    return context, sources


def _retrieve_timetable(db: Session, user: User) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    query = db.query(TimetableSlot).filter(TimetableSlot.is_active.is_(True))
    if user.role == UserRole.STUDENT:
        enrolled_ids = [e.course_id for e in db.query(Enrollment).filter(Enrollment.student_id == user.id).all()]
        if not enrolled_ids:
            return [], []
        query = query.filter(TimetableSlot.course_id.in_(enrolled_ids))
    elif user.role == UserRole.FACULTY:
        taught_ids = [c.id for c in db.query(Course).filter(Course.faculty_id == user.id).all()]
        if not taught_ids:
            return [], []
        query = query.filter(TimetableSlot.course_id.in_(taught_ids))

    slots = query.all()
    if not slots:
        return [], []

    def slot_sort_key(slot: TimetableSlot) -> Tuple[int, str]:
        day_index = DAY_ORDER.index(slot.day_of_week) if slot.day_of_week in DAY_ORDER else 99
        return (day_index, slot.start_time)

    slots.sort(key=slot_sort_key)

    context: List[Dict[str, Any]] = []
    sources: List[Dict[str, Any]] = []
    for s in slots[:8]:
        course = s.course
        context.append({"type": "timetable", "course_code": course.code if course else "", "course_title": course.title if course else "", "day": s.day_of_week, "start_time": s.start_time, "end_time": s.end_time, "room": s.room, "data_source": s.data_source})
        sources.append({"type": "Timetable", "id": s.id, "title": f"{course.code if course else ''} ({s.day_of_week} {s.start_time})", "meta": f"Room {s.room} • {s.data_source}", "link": _build_source_link(user, "timetable", s.id)})
    return context, sources


def _retrieve_attendance(db: Session, user: User) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    if user.role == UserRole.STUDENT:
        summary = calculate_attendance_summary(db, user.id)
        if summary["total_classes"] == 0:
            return [], []
        context: List[Dict[str, Any]] = []
        sources: List[Dict[str, Any]] = []
        overall_source = summary["courses"][0]["data_source"] if summary["courses"] else DATA_SOURCE_VERIFIED_OPERATIONAL
        context.append({
            "type": "attendance_summary",
            "overall_percentage": summary["overall_percentage"],
            "total_classes": summary["total_classes"],
            "present": summary["present"],
            "late": summary["late"],
            "absent": summary["absent"],
            "data_source": overall_source,
        })
        for c in summary["courses"][:6]:
            context.append({
                "type": "attendance_course",
                "course_code": c["course_code"],
                "course_title": c["course_title"],
                "percentage": c["percentage"],
                "present": c["present"],
                "late": c["late"],
                "absent": c["absent"],
                "total_classes": c["total_classes"],
                "data_source": c["data_source"],
            })
            sources.append({"type": "Attendance", "id": c["course_id"], "title": f"{c['course_code']}: {c['percentage']}%", "meta": f"{c['present'] + c['late']}/{c['total_classes']} attended", "link": _build_source_link(user, "academic", c["course_id"])})
        return context, sources

    if user.role == UserRole.FACULTY:
        taught_ids = [c.id for c in db.query(Course).filter(Course.faculty_id == user.id).all()]
        count = db.query(Attendance).filter(Attendance.course_id.in_(taught_ids)).count() if taught_ids else 0
    else:
        count = db.query(Attendance).count()

    if count == 0:
        return [], []
    return ([{"type": "attendance_overview", "total_records": count, "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL}], [])


def _retrieve_results(db: Session, user: User) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    if user.role == UserRole.STUDENT:
        rows = db.query(Result).filter(Result.student_id == user.id).all()
        if not rows:
            return [], []
        context: List[Dict[str, Any]] = []
        sources: List[Dict[str, Any]] = []
        for r in rows[:8]:
            course = r.course
            total = r.internal_marks + r.exam_marks
            context.append({"type": "result", "course_code": course.code if course else "", "course_title": course.title if course else "", "internal_marks": r.internal_marks, "exam_marks": r.exam_marks, "total_marks": total, "data_source": r.data_source})
            sources.append({"type": "Result", "id": r.id, "title": f"{course.code if course else ''}: {total} marks", "meta": f"Internal {r.internal_marks} + Exam {r.exam_marks}", "link": _build_source_link(user, "exam", r.id)})
        return context, sources

    if user.role == UserRole.FACULTY:
        taught_ids = [c.id for c in db.query(Course).filter(Course.faculty_id == user.id).all()]
        count = db.query(Result).filter(Result.course_id.in_(taught_ids)).count() if taught_ids else 0
    else:
        count = db.query(Result).count()

    if count == 0:
        return [], []
    return ([{"type": "results_overview", "total_result_records": count, "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL}], [])


def _retrieve_library(db: Session, user: User, question_lower: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Strictly separate book availability & issued books from general library link requests."""
    context: List[Dict[str, Any]] = []
    sources: List[Dict[str, Any]] = []

    asking_return = any(w in question_lower for w in ["return", "due", "my issued", "issued book", "borrowed", "my book"])
    asking_availability = any(w in question_lower for w in ["book", "books", "available", "availability", "copies"])
    asking_library_link = any(w in question_lower for w in ["link", "website", "url", "portal", "page"])

    if asking_return and user.role == UserRole.STUDENT:
        issues = db.query(BookIssue).filter(BookIssue.student_id == user.id, BookIssue.return_date.is_(None)).order_by(BookIssue.due_date.asc()).all()
        for issue in issues:
            book_title = issue.book.title if issue.book else "Unknown book"
            due_str = format_readable_date(issue.due_date)
            context.append({"type": "book_issue", "book_title": book_title, "issue_date": format_readable_date(issue.issue_date), "due_date": due_str, "data_source": issue.data_source})
            sources.append({"type": "Issued Book", "id": issue.id, "title": book_title, "meta": f"Due {due_str}", "link": _build_source_link(user, "book_issue", issue.id)})
        return context, sources

    if asking_library_link:
        lib_info = db.query(CollegeInfo).filter(CollegeInfo.topic == "Library").first()
        if lib_info:
            context.append({"type": "college_info", "topic": lib_info.topic, "details": lib_info.details, "data_source": DATA_SOURCE_VERIFIED_COLLEGE})
            sources.append({"type": "College Info", "id": lib_info.id, "title": lib_info.topic, "meta": "Verified College Fact", "link": _build_source_link(user, "college_info", lib_info.id)})
        return context, sources

    keywords = [w for w in _extract_keywords(question_lower) if len(w) >= 3]
    query = db.query(Book).filter(Book.is_active.is_(True))
    if keywords:
        filters = []
        for kw in keywords[:4]:
            pat = "%" + kw + "%"
            filters.append(Book.title.ilike(pat))
            filters.append(Book.author.ilike(pat))
            filters.append(Book.category.ilike(pat))
        books = query.filter(or_(*filters)).limit(6).all()
    else:
        books = query.order_by(Book.title.asc()).limit(6).all()

    for b in books:
        issued = db.query(BookIssue).filter(BookIssue.book_id == b.id, BookIssue.return_date.is_(None)).count()
        available = max(0, b.total_copies - issued)
        context.append({"type": "book", "title": b.title, "author": b.author, "category": b.category, "total_copies": b.total_copies, "available_copies": available, "status": "Available" if available > 0 else "Currently issued out", "data_source": b.data_source})
        sources.append({"type": "Library Book", "id": b.id, "title": b.title, "meta": f"{available}/{b.total_copies} available", "link": _build_source_link(user, "book", b.id)})

    # If the user asked strictly for available books and the catalog is empty, return empty (NO unrelated notices!).
    if not context and not asking_availability:
        lib_info = db.query(CollegeInfo).filter(CollegeInfo.topic == "Library").first()
        if lib_info:
            context.append({"type": "college_info", "topic": lib_info.topic, "details": lib_info.details, "data_source": DATA_SOURCE_VERIFIED_COLLEGE})
            sources.append({"type": "College Info", "id": lib_info.id, "title": lib_info.topic, "meta": "Verified College Fact", "link": _build_source_link(user, "college_info", lib_info.id)})

    return context, sources


def _retrieve_admin_stats(db: Session, user: User) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    if user.role != UserRole.ADMIN:
        return [], []
    pending_statuses = [
        ComplaintStatus.SUBMITTED,
        ComplaintStatus.UNDER_REVIEW,
        ComplaintStatus.ASSIGNED,
        ComplaintStatus.IN_PROGRESS,
    ]
    stats = {
        "type": "admin_stats",
        "total_students": db.query(User).filter(User.role == UserRole.STUDENT, User.is_active.is_(True)).count(),
        "total_faculty": db.query(User).filter(User.role == UserRole.FACULTY, User.is_active.is_(True)).count(),
        "total_departments": db.query(Department).count(),
        "total_notices": db.query(Notice).count(),
        "total_complaints": db.query(Complaint).count(),
        "pending_complaints": db.query(Complaint).filter(Complaint.status.in_(pending_statuses)).count(),
        "total_courses": db.query(Course).filter(Course.is_active.is_(True)).count(),
        "total_books": db.query(Book).filter(Book.is_active.is_(True)).count(),
        "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL,
    }
    return [stats], [{"type": "Dashboard", "id": 0, "title": "Campus Summary Stats", "meta": "Admin Dashboard", "link": "dashboard.html"}]


def retrieve_campus_data(
    db: Session,
    user: User,
    category: str,
    question: str,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    context: List[Dict[str, Any]] = []
    sources: List[Dict[str, Any]] = []
    today = date.today()
    now_utc = datetime.now(timezone.utc)
    q_lower = question.lower()

    if category in ("off_topic", "unsupported", "clarification"):
        return context, sources
    if category == "profile":
        return _retrieve_profile(user)
    if category == "complaint":
        return _retrieve_complaints(db, user, question)
    if category == "college_info":
        return _retrieve_college_info(db, user, q_lower)
    if category == "sports":
        return _retrieve_sports_results(db, user, q_lower)
    if category == "departments":
        return _retrieve_departments(db, user, q_lower)
    if category == "faculty":
        return _retrieve_courses_or_faculty(db, user, q_lower, "faculty")
    if category == "courses":
        return _retrieve_courses_or_faculty(db, user, q_lower, "courses")
    if category == "timetable":
        return _retrieve_timetable(db, user)
    if category == "attendance":
        return _retrieve_attendance(db, user)
    if category == "results":
        return _retrieve_results(db, user)
    if category == "library":
        return _retrieve_library(db, user, q_lower)
    if category == "admin_stats":
        return _retrieve_admin_stats(db, user)

    if category == "scholarship":
        for row in db.query(CollegeInfo).filter(CollegeInfo.topic == "Scholarships").all():
            context.append({"type": "college_info", "topic": row.topic, "details": row.details, "data_source": DATA_SOURCE_VERIFIED_COLLEGE})
            sources.append({"type": "College Info", "id": row.id, "title": row.topic, "meta": "Verified College Fact", "link": _build_source_link(user, "college_info", row.id)})
        for n in db.query(Notice).filter(Notice.status == "Published", Notice.category == "Scholarship").order_by(Notice.published_at.desc()).limit(4).all():
            context.append({"type": "notice", "title": n.title, "category": n.category, "published_at": format_readable_date(n.published_at), "description": n.description[:300], "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": "Notice", "id": n.id, "title": n.title, "meta": format_readable_date(n.published_at), "link": _build_source_link(user, "notice", n.id)})
        return context, sources

    if category == "examination":
        # If the student explicitly asked for examination NOTICES, return ONLY Examination notices!
        asking_notices_only = "notice" in q_lower or "notices" in q_lower or "announcement" in q_lower
        if not asking_notices_only:
            for rec in db.query(AcademicRecord).filter(AcademicRecord.category == "Examination Schedule").order_by(AcademicRecord.event_date.asc().nullslast()).limit(6).all():
                context.append({"type": "examination", "title": rec.title, "date": format_readable_date(rec.event_date), "time_slot": rec.time_slot or "Check notice", "venue": rec.venue or "Campus Exam Hall", "subject_code": rec.subject_code or "", "semester": rec.semester, "description": rec.description, "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
                sources.append({"type": "Exam Schedule", "id": rec.id, "title": rec.title, "meta": format_readable_date(rec.event_date), "link": _build_source_link(user, "exam", rec.id)})
        for n in db.query(Notice).filter(Notice.category == "Examination", Notice.status == "Published").order_by(Notice.published_at.desc()).limit(5).all():
            context.append({"type": "notice", "title": n.title, "category": n.category, "published_at": format_readable_date(n.published_at), "description": n.description[:300], "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": "Notice", "id": n.id, "title": n.title, "meta": f"Exam Notice • {format_readable_date(n.published_at)}", "link": _build_source_link(user, "notice", n.id)})
        return context, sources

    if category == "holiday":
        holidays = db.query(AcademicRecord).filter(AcademicRecord.category == "Holiday").order_by(AcademicRecord.event_date.asc().nullslast()).limit(8).all()
        upcoming = [h for h in holidays if h.event_date and h.event_date >= today]
        for h in (upcoming if upcoming else holidays):
            context.append({"type": "holiday", "title": h.title, "date": format_readable_date(h.event_date), "end_date": format_readable_date(h.end_date) if h.end_date else None, "description": h.description, "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": "Holiday", "id": h.id, "title": h.title, "meta": format_readable_date(h.event_date), "link": _build_source_link(user, "academic", h.id)})
        return context, sources

    if category == "placement":
        for n in db.query(Notice).filter(Notice.category == "Placement", Notice.status == "Published").order_by(Notice.published_at.desc()).limit(5).all():
            context.append({"type": "notice", "title": n.title, "category": n.category, "published_at": format_readable_date(n.published_at), "description": n.description[:350], "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": "Placement Notice", "id": n.id, "title": n.title, "meta": format_readable_date(n.published_at), "link": _build_source_link(user, "notice", n.id)})
        if "package" in q_lower or "recruiter" in q_lower:
            for fact in db.query(CollegeInfo).filter(CollegeInfo.topic.in_(["Highest package shown on website", "Recruiters"])).all():
                context.append({"type": "college_info", "topic": fact.topic, "details": fact.details, "data_source": DATA_SOURCE_VERIFIED_COLLEGE})
                sources.append({"type": "College Info", "id": fact.id, "title": fact.topic, "meta": "Verified College Fact", "link": _build_source_link(user, "college_info", fact.id)})
        return context, sources

    if category == "event":
        events = db.query(Event).order_by(Event.event_date.asc()).all()
        upcoming = [e for e in events if (ensure_utc(e.event_date) or now_utc) >= now_utc]
        for e in (upcoming if upcoming else events)[:5]:
            context.append({"type": "event", "title": e.title, "category": e.category, "date": format_readable_date(e.event_date), "venue": e.venue, "organizer": e.organizer or "JIS College of Engineering", "description": e.description[:300], "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": "Event", "id": e.id, "title": e.title, "meta": f"{format_readable_date(e.event_date)} • {e.venue}", "link": _build_source_link(user, "event", e.id)})
        return context, sources

    if category == "academic_calendar":
        for r in db.query(AcademicRecord).filter(AcademicRecord.category.in_(["Academic Calendar", "Semester Info", "Important Date", "Department Update"])).order_by(AcademicRecord.event_date.asc().nullslast()).limit(8).all():
            context.append({"type": "academic_record", "title": r.title, "category": r.category, "date": format_readable_date(r.event_date), "semester": r.semester, "description": r.description[:300], "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": r.category, "id": r.id, "title": r.title, "meta": format_readable_date(r.event_date), "link": _build_source_link(user, "academic", r.id)})
        return context, sources

    if category == "notice":
        query = db.query(Notice).filter(Notice.status == "Published")
        if "scholarship" in q_lower:
            query = query.filter(Notice.category == "Scholarship")
        elif "important" in q_lower:
            query = query.filter(Notice.is_important.is_(True))
        for n in query.order_by(Notice.published_at.desc()).limit(5).all():
            context.append({"type": "notice", "title": n.title, "category": n.category, "important": n.is_important, "published_at": format_readable_date(n.published_at), "description": n.description[:300], "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": "Notice", "id": n.id, "title": n.title, "meta": f"{n.category} • {format_readable_date(n.published_at)}", "link": _build_source_link(user, "notice", n.id)})
        return context, sources

    # General fallback: strictly keyword-based on college_info and titles (never random dump!).
    info_ctx, info_src = _retrieve_college_info(db, user, q_lower)
    context.extend(info_ctx)
    sources.extend(info_src)

    keywords = [w for w in _extract_keywords(q_lower) if len(w) >= 4]
    if keywords:
        for s in db.query(SportsResult).filter(or_(*[SportsResult.game.ilike("%" + kw + "%") for kw in keywords[:4]])).order_by(SportsResult.match_date.desc()).limit(3).all():
            date_text = format_readable_date(s.match_date)
            context.append({"type": "sports_result", "game": s.game, "result": s.result, "match_date": date_text, "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": "Sports Result", "id": s.id, "title": s.game, "meta": date_text, "link": _build_source_link(user, "sports", s.id)})
        for n in db.query(Notice).filter(Notice.status == "Published", or_(*[Notice.title.ilike("%" + kw + "%") for kw in keywords[:4]])).order_by(Notice.published_at.desc()).limit(3).all():
            context.append({"type": "notice", "title": n.title, "category": n.category, "published_at": format_readable_date(n.published_at), "description": n.description[:250], "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": "Notice", "id": n.id, "title": n.title, "meta": format_readable_date(n.published_at), "link": _build_source_link(user, "notice", n.id)})
        for e in db.query(Event).filter(or_(*[Event.title.ilike("%" + kw + "%") for kw in keywords[:4]])).order_by(Event.event_date.asc()).limit(3).all():
            context.append({"type": "event", "title": e.title, "date": format_readable_date(e.event_date), "venue": e.venue, "description": e.description[:250], "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": "Event", "id": e.id, "title": e.title, "meta": format_readable_date(e.event_date), "link": _build_source_link(user, "event", e.id)})
        for r in db.query(AcademicRecord).filter(or_(*[AcademicRecord.title.ilike("%" + kw + "%") for kw in keywords[:4]])).order_by(AcademicRecord.event_date.asc().nullslast()).limit(3).all():
            context.append({"type": "academic_record", "title": r.title, "category": r.category, "date": format_readable_date(r.event_date), "description": r.description[:250], "data_source": DATA_SOURCE_VERIFIED_OPERATIONAL})
            sources.append({"type": r.category, "id": r.id, "title": r.title, "meta": format_readable_date(r.event_date), "link": _build_source_link(user, "academic", r.id)})

    return context, sources


def retrieve_for_categories(
    db: Session,
    user: User,
    categories: List[str],
    question: str,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    combined_context: List[Dict[str, Any]] = []
    combined_sources: List[Dict[str, Any]] = []
    seen_keys = set()

    for cat in categories:
        cat_context, cat_sources = retrieve_campus_data(db, user, cat, question)
        for index in range(len(cat_context)):
            rec = cat_context[index]
            src = cat_sources[index] if index < len(cat_sources) else None
            dedupe_key = (src["type"], src["id"]) if src else (rec.get("type"), str(rec.get("title") or rec.get("topic") or rec.get("game") or rec.get("ticket") or rec.get("overall_percentage")))
            if dedupe_key in seen_keys:
                continue
            seen_keys.add(dedupe_key)
            combined_context.append(rec)
            if src:
                combined_sources.append(src)

    return combined_context[:8], combined_sources[:8]
