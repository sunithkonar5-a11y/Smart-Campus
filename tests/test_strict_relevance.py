"""Strict relevance, accuracy, empty-table, ambiguity, and error-outcome tests for SmartCampus AI."""
from datetime import date, datetime, timezone
from unittest.mock import patch

import pytest

from backend.ai.query_classifier import analyze_query
from backend.ai.response_validator import DB_ERROR_MESSAGE, is_unavailable_answer
from backend.config import settings
from backend.database import SessionLocal
from backend.models.campus_info import SportsResult
from backend.models.department import Department
from backend.models.lms import (
    Attendance,
    Book,
    BookIssue,
    Course,
    DATA_SOURCE_SYNTHETIC_DEMO,
    Enrollment,
    Result,
    TimetableSlot,
)
from backend.models.user import User
from backend.security import reset_assistant_rate_limits
from tests.conftest import auth_headers


class FakeGroqResponse:
    """Simple stand-in for an httpx response when mocking Groq."""

    def __init__(self, status_code: int, body: dict):
        self.status_code = status_code
        self._body = body

    def json(self) -> dict:
        return self._body


@pytest.fixture(autouse=True)
def _reset_limits():
    reset_assistant_rate_limits()
    yield
    reset_assistant_rate_limits()
    _clear_lms_and_sports()


def _ask(client, headers: dict, question: str) -> dict:
    res = client.post("/api/assistant/ask", headers=headers, json={"question": question})
    assert res.status_code == 200, res.text
    return res.json()


def _clear_lms_and_sports():
    """Keep each test isolated by clearing only the extra LMS and sports tables in the temp test DB."""
    db = SessionLocal()
    try:
        db.query(BookIssue).delete()
        db.query(Book).delete()
        db.query(Result).delete()
        db.query(Attendance).delete()
        db.query(TimetableSlot).delete()
        db.query(Enrollment).delete()
        db.query(Course).delete()
        db.query(SportsResult).delete()
        db.commit()
    finally:
        db.close()


def test_01_sports_empty_returns_honest_message_without_notices(client):
    """When sports_results is empty, never fall back to exam/placement/scholarship notices."""
    _clear_lms_and_sports()
    analysis = analyze_query("Who won the latest sports match?")
    assert analysis["categories"] == ["sports"]

    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    data = _ask(client, headers, "Who won the latest sports match?")
    assert data["category"] == "sports"
    assert data["mode"] == "verified_db"
    assert data["answer"] == "Sorry, no verified sports match result is currently available in SmartCampus."
    assert data["sources"] == []
    assert is_unavailable_answer(data["answer"]) is True


def test_01b_sports_populated_returns_latest_match_by_date(client):
    """With multiple sports rows, return results ordered by match_date descending."""
    _clear_lms_and_sports()
    db = SessionLocal()
    try:
        db.add(SportsResult(game="Old Football Cup", result="CSE won 2-1", match_date=date(2026, 1, 10)))
        db.add(SportsResult(game="Inter-Dept Cricket Final", result="IT defeated ECE by 18 runs", match_date=date(2026, 12, 20)))
        db.commit()
    finally:
        db.close()

    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    data = _ask(client, headers, "Who won the latest sports match?")
    assert data["category"] == "sports"
    assert data["mode"] == "verified_db"
    assert "Inter-Dept Cricket Final" in data["answer"]
    assert "IT defeated ECE by 18 runs" in data["answer"]
    assert data["answer"].index("Inter-Dept Cricket Final") < data["answer"].index("Old Football Cup")
    for src in data["sources"]:
        assert src["type"] == "Sports Result"


def test_02_complaint_status_returns_matching_sources_only(client):
    """Student asking complaint status gets exact complaints, statuses, and only Complaint sources."""
    analysis = analyze_query("What is my complaint status?")
    assert analysis["categories"] == ["complaint"]
    assert analysis["needs_personal_data"] is True

    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    data = _ask(client, headers, "What is my complaint status?")
    assert data["category"] == "complaint"
    assert data["mode"] == "verified_db"
    assert "SC-10421A" in data["answer"]
    assert "In Progress" in data["answer"]
    assert len(data["sources"]) >= 2
    for src in data["sources"]:
        assert src["type"] == "Complaint"


def test_03_plural_recent_complaints_returns_multiple(client):
    """Plural 'Show my recent complaints.' must list multiple complaints, not truncate to 1."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    plural = _ask(client, headers, "Show my recent complaints.")
    assert plural["category"] == "complaint"
    assert "SC-10421A" in plural["answer"]
    assert "SC-10489B" in plural["answer"]
    assert len(plural["sources"]) >= 2

    singular = _ask(client, headers, "What is my recent complaint?")
    assert singular["category"] == "complaint"
    assert len(singular["sources"]) == 1


def test_04_attendance_empty_and_populated(client):
    """Attendance returns honest empty message when missing, and exact backend % when populated."""
    _clear_lms_and_sports()
    analysis = analyze_query("What is my attendance percentage?")
    assert analysis["categories"] == ["attendance"]
    assert analysis["needs_calculation"] is True

    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    empty_data = _ask(client, headers, "What is my attendance percentage?")
    assert empty_data["category"] == "attendance"
    assert "no attendance record" in empty_data["answer"].lower()
    assert empty_data["sources"] == []

    db = SessionLocal()
    try:
        student = db.query(User).filter(User.email == "student@jiscollege.ac.in").first()
        dept = db.query(Department).first()
        assert student is not None and dept is not None
        course = Course(
            code="IT-501",
            title="Operating Systems",
            department_id=dept.id,
            semester=5,
            credits=4,
            data_source=DATA_SOURCE_SYNTHETIC_DEMO,
        )
        db.add(course)
        db.flush()
        db.add(Enrollment(student_id=student.id, course_id=course.id, data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.add(Attendance(student_id=student.id, course_id=course.id, class_date=date(2026, 12, 1), status="Present", data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.add(Attendance(student_id=student.id, course_id=course.id, class_date=date(2026, 12, 2), status="Present", data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.add(Attendance(student_id=student.id, course_id=course.id, class_date=date(2026, 12, 3), status="Late", data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.add(Attendance(student_id=student.id, course_id=course.id, class_date=date(2026, 12, 4), status="Absent", data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.commit()
    finally:
        db.close()

    pop_data = _ask(client, headers, "What is my attendance percentage?")
    assert pop_data["category"] == "attendance"
    assert pop_data["mode"] == "verified_db"
    assert "75.0%" in pop_data["answer"]
    assert "synthetic demonstration" in pop_data["answer"].lower()
    assert len(pop_data["sources"]) == 1
    assert pop_data["sources"][0]["type"] == "Attendance"


def test_05_timetable_empty_and_populated(client):
    """Timetable returns honest empty message when missing, and exact slot when populated."""
    _clear_lms_and_sports()
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    empty_data = _ask(client, headers, "When is my next class?")
    assert empty_data["category"] == "timetable"
    assert "no timetable entry" in empty_data["answer"].lower()
    assert empty_data["sources"] == []

    db = SessionLocal()
    try:
        student = db.query(User).filter(User.email == "student@jiscollege.ac.in").first()
        dept = db.query(Department).first()
        assert student is not None and dept is not None
        course = Course(
            code="IT-502",
            title="Computer Networks",
            department_id=dept.id,
            semester=5,
            credits=3,
            data_source=DATA_SOURCE_SYNTHETIC_DEMO,
        )
        db.add(course)
        db.flush()
        db.add(Enrollment(student_id=student.id, course_id=course.id, data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.add(TimetableSlot(
            course_id=course.id,
            day_of_week="Monday",
            start_time="10:00",
            end_time="11:00",
            room="B-204",
            data_source=DATA_SOURCE_SYNTHETIC_DEMO,
        ))
        db.commit()
    finally:
        db.close()

    pop_data = _ask(client, headers, "When is my next class?")
    assert pop_data["category"] == "timetable"
    assert "IT-502" in pop_data["answer"]
    assert "B-204" in pop_data["answer"]
    assert pop_data["sources"][0]["type"] == "Timetable"


def test_06_it_hod_returns_only_it_department(client):
    """Asking 'Who is the IT HOD?' must return only IT, never all 5 departments."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    data = _ask(client, headers, "Who is the IT HOD?")
    assert data["category"] == "departments"
    assert data["mode"] == "verified_db"
    assert "Information Technology" in data["answer"]
    assert len(data["sources"]) == 1
    assert data["sources"][0]["type"] == "Department"
    assert "(IT)" in data["sources"][0]["title"]


def test_07_examination_notices_only_returns_exam_notices(client):
    """Asking for 'latest examination notices' returns only Examination notices, not schedules or other categories."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    data = _ask(client, headers, "What are the latest examination notices?")
    assert data["category"] == "examination"
    assert data["mode"] == "verified_db"
    assert len(data["sources"]) >= 1
    for src in data["sources"]:
        assert src["type"] == "Notice"
        assert "Exam Notice" in src["meta"]


def test_08_library_availability_empty_and_populated(client):
    """Empty books catalog never returns college_info:Library URL or notices; populated catalog computes available copies."""
    _clear_lms_and_sports()
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    empty_data = _ask(client, headers, "Which books are currently available?")
    assert empty_data["category"] == "library"
    assert "no matching library book record" in empty_data["answer"].lower()
    assert empty_data["sources"] == []

    db = SessionLocal()
    try:
        student = db.query(User).filter(User.email == "student@jiscollege.ac.in").first()
        assert student is not None
        book = Book(
            title="Clean Code",
            author="Robert Martin",
            category="CS",
            total_copies=3,
            data_source=DATA_SOURCE_SYNTHETIC_DEMO,
        )
        db.add(book)
        db.flush()
        db.add(BookIssue(
            book_id=book.id,
            student_id=student.id,
            issue_date=datetime(2026, 12, 1, tzinfo=timezone.utc).date(),
            due_date=datetime(2026, 12, 20, tzinfo=timezone.utc).date(),
            data_source=DATA_SOURCE_SYNTHETIC_DEMO,
        ))
        db.commit()
    finally:
        db.close()

    pop_data = _ask(client, headers, "Which books are currently available?")
    assert pop_data["category"] == "library"
    assert "Clean Code" in pop_data["answer"]
    assert "2 of 3 copies available" in pop_data["answer"]
    assert len(pop_data["sources"]) == 1
    assert pop_data["sources"][0]["type"] == "Library Book"


def test_09_latest_examination_result_never_returns_exam_schedules(client):
    """Empty results table must never fall back to exam schedules."""
    _clear_lms_and_sports()
    analysis = analyze_query("What was my latest examination result?")
    assert analysis["categories"] == ["results"]

    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    empty_data = _ask(client, headers, "What was my latest examination result?")
    assert empty_data["category"] == "results"
    assert "no examination result record" in empty_data["answer"].lower()
    assert empty_data["sources"] == []

    db = SessionLocal()
    try:
        student = db.query(User).filter(User.email == "student@jiscollege.ac.in").first()
        dept = db.query(Department).first()
        assert student is not None and dept is not None
        course = Course(
            code="IT-503",
            title="DBMS",
            department_id=dept.id,
            semester=5,
            credits=4,
            data_source=DATA_SOURCE_SYNTHETIC_DEMO,
        )
        db.add(course)
        db.flush()
        db.add(Result(student_id=student.id, course_id=course.id, internal_marks=24, exam_marks=66, data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.commit()
    finally:
        db.close()

    pop_data = _ask(client, headers, "What was my latest examination result?")
    assert pop_data["category"] == "results"
    assert "IT-503" in pop_data["answer"]
    assert "90" in pop_data["answer"]
    assert pop_data["sources"][0]["type"] == "Result"


def test_10_placement_announcement_only_returns_placement_notices(client):
    """Placement query must not pull unrelated scholarship, library, or exam notices."""
    analysis = analyze_query("What is the latest placement announcement?")
    assert analysis["categories"] == ["placement"]

    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    data = _ask(client, headers, "What is the latest placement announcement?")
    assert data["category"] == "placement"
    assert data["mode"] == "verified_db"
    assert len(data["sources"]) >= 1
    for src in data["sources"]:
        assert src["type"] == "Placement Notice"


def test_11_off_topic_weather_blocked_with_empty_sources(client):
    """Off-topic questions trigger Outcome D policy_guard with empty sources."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    data = _ask(client, headers, "Tell me the weather tomorrow.")
    assert data["category"] == "off_topic"
    assert data["mode"] == "policy_guard"
    assert data["sources"] == []


def test_12_compare_attendance_and_examination_results(client):
    """Multi-category comparison routes to ['attendance', 'results'] and handles empty + Groq failure safely."""
    _clear_lms_and_sports()
    analysis = analyze_query("Compare my attendance and examination results.")
    assert analysis["categories"] == ["attendance", "results"]
    assert analysis["needs_llm_synthesis"] is True

    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    empty_data = _ask(client, headers, "Compare my attendance and examination results.")
    assert empty_data["sources"] == []
    assert is_unavailable_answer(empty_data["answer"]) is True

    # Populate both tables
    db = SessionLocal()
    try:
        student = db.query(User).filter(User.email == "student@jiscollege.ac.in").first()
        dept = db.query(Department).first()
        assert student is not None and dept is not None
        course = Course(
            code="IT-504",
            title="Software Engineering",
            department_id=dept.id,
            semester=5,
            credits=3,
            data_source=DATA_SOURCE_SYNTHETIC_DEMO,
        )
        db.add(course)
        db.flush()
        db.add(Enrollment(student_id=student.id, course_id=course.id, data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.add(Attendance(student_id=student.id, course_id=course.id, class_date=date(2026, 12, 10), status="Present", data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.add(Result(student_id=student.id, course_id=course.id, internal_marks=25, exam_marks=70, data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.commit()
    finally:
        db.close()

    # Mock Groq 429 rate-limit failure -> safe verified_db fallback with both categories
    old_key = settings.GROQ_API_KEY
    settings.GROQ_API_KEY = "mock-key"
    try:
        with patch("backend.ai.groq_client.httpx.Client.post", return_value=FakeGroqResponse(429, {"error": "rate_limit"})):
            data = _ask(client, headers, "Compare my attendance and examination results.")
    finally:
        settings.GROQ_API_KEY = old_key

    assert data["mode"] == "verified_db"
    assert "100.0%" in data["answer"]
    assert "95" in data["answer"]
    source_types = {s["type"] for s in data["sources"]}
    assert "Attendance" in source_types
    assert "Result" in source_types


def test_13_ambiguous_status_question_triggers_clarification(client):
    """Short ambiguous questions trigger Outcome C clarification with empty sources."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    data = _ask(client, headers, "Tell me about my status")
    assert data["category"] == "clarification"
    assert data["mode"] == "clarification"
    assert data["sources"] == []
    assert "clarify" in data["answer"].lower()


def test_14_database_error_returns_outcome_e_not_unavailable(client):
    """A database failure must return mode='error' and DB_ERROR_MESSAGE, never disguise as unavailable."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    with patch("backend.ai.assistant_service.retrieve_for_categories", side_effect=RuntimeError("simulated DB failure")):
        data = _ask(client, headers, "What is my complaint status?")
    assert data["mode"] == "error"
    assert data["answer"] == DB_ERROR_MESSAGE
    assert data["sources"] == []
