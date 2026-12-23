"""Tests for integrated smartcampus_db schema, expanded AI categories, RBAC, and synthetic data labeling."""
from datetime import date, timedelta
from unittest.mock import patch

import pytest

from backend.config import settings
from backend.database import SessionLocal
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


class FakeGroqResp:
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


@pytest.fixture(scope="module")
def lms_seed():
    """Create isolated LMS records for testuser@jiscollege.ac.in (never touches student@)."""
    db = SessionLocal()
    try:
        dept = db.query(Department).filter(Department.code == "IT").first()
        fac_it = db.query(User).filter(User.email == "faculty@jiscollege.ac.in").first()
        fac_cse = db.query(User).filter(User.email == "rohan.b@jiscollege.ac.in").first()
        stu_test = db.query(User).filter(User.email == "testuser@jiscollege.ac.in").first()
        assert dept and fac_it and fac_cse and stu_test

        course_it = Course(
            department_id=dept.id,
            faculty_id=fac_it.id,
            code="PCC-IT999",
            title="Distributed Systems",
            semester=6,
            credits=4,
            data_source=DATA_SOURCE_SYNTHETIC_DEMO,
            is_active=True,
        )
        course_other = Course(
            department_id=dept.id,
            faculty_id=fac_cse.id,
            code="PCC-CS999",
            title="Compiler Design",
            semester=6,
            credits=3,
            data_source="verified_operational",
            is_active=True,
        )
        db.add_all([course_it, course_other])
        db.flush()

        db.add(Enrollment(student_id=stu_test.id, course_id=course_it.id, data_source=DATA_SOURCE_SYNTHETIC_DEMO))
        db.add(
            TimetableSlot(
                course_id=course_it.id,
                day_of_week="Monday",
                start_time="10:00",
                end_time="11:00",
                room="B-305",
                data_source=DATA_SOURCE_SYNTHETIC_DEMO,
                is_active=True,
            )
        )
        # Attendance: 3 Present + 1 Late + 1 Absent = 4/5 = 80.0%
        base_day = date(2026, 12, 1)
        statuses = ["Present", "Present", "Present", "Late", "Absent"]
        for i, st in enumerate(statuses):
            db.add(
                Attendance(
                    student_id=stu_test.id,
                    course_id=course_it.id,
                    class_date=base_day + timedelta(days=i),
                    status=st,
                    data_source=DATA_SOURCE_SYNTHETIC_DEMO,
                )
            )
        db.add(
            Result(
                student_id=stu_test.id,
                course_id=course_it.id,
                internal_marks=28,
                exam_marks=64,
                data_source=DATA_SOURCE_SYNTHETIC_DEMO,
            )
        )
        book = Book(
            title="Database System Concepts",
            author="Silberschatz",
            category="Computer Science",
            total_copies=2,
            data_source="verified_operational",
            is_active=True,
        )
        db.add(book)
        db.flush()
        issue = BookIssue(
            book_id=book.id,
            student_id=stu_test.id,
            issue_date=date(2026, 12, 15),
            due_date=date(2026, 12, 29),
            return_date=None,
            data_source="verified_operational",
        )
        db.add(issue)
        db.commit()
        return {
            "course_it_id": course_it.id,
            "course_other_id": course_other.id,
            "book_id": book.id,
            "stu_test_id": stu_test.id,
        }
    finally:
        db.close()


def test_departments_category(client, lms_seed):
    headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "Which departments are available?"})
    assert res.status_code == 200
    assert res.json()["category"] == "departments"
    assert "Information Technology" in res.json()["answer"]


def test_courses_and_faculty_categories_with_synthetic_label(client, lms_seed):
    headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")

    res_fac = client.post("/api/assistant/ask", headers=headers, json={"question": "Who teaches my subject?"})
    assert res_fac.status_code == 200
    assert res_fac.json()["category"] == "faculty"
    assert "Ananya Chatterjee" in res_fac.json()["answer"]
    assert "synthetic" in res_fac.json()["answer"].lower()

    res_crs = client.post("/api/assistant/ask", headers=headers, json={"question": "What are my courses?"})
    assert res_crs.status_code == 200
    assert res_crs.json()["category"] == "courses"
    assert "Distributed Systems" in res_crs.json()["answer"]


def test_timetable_next_class_category(client, lms_seed):
    headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "What is my next class?"})
    assert res.status_code == 200
    assert res.json()["category"] == "timetable"
    assert "B-305" in res.json()["answer"]
    assert "synthetic" in res.json()["answer"].lower()


def test_attendance_exact_python_calculation_and_synthetic_warning(client, lms_seed):
    headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")
    # Check dedicated API
    api_res = client.get("/api/attendance/summary", headers=headers)
    assert api_res.status_code == 200
    assert api_res.json()["overall_percentage"] == 80.0
    assert api_res.json()["total_classes"] == 5

    # Check assistant uses exact backend-calculated 80.0%
    ai_res = client.post("/api/assistant/ask", headers=headers, json={"question": "Show my attendance percentage"})
    assert ai_res.status_code == 200
    assert ai_res.json()["category"] == "attendance"
    assert "80.0%" in ai_res.json()["answer"]
    assert "synthetic" in ai_res.json()["answer"].lower()


def test_exam_results_category(client, lms_seed):
    headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "What are my examination marks?"})
    assert res.status_code == 200
    assert res.json()["category"] == "results"
    assert "92" in res.json()["answer"]  # 28 + 64
    assert "synthetic" in res.json()["answer"].lower()


def test_library_availability_and_issued_book_due_date(client, lms_seed):
    headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")

    avail = client.post(
        "/api/assistant/ask",
        headers=headers,
        json={"question": "Is Database System Concepts available in the library?"},
    )
    assert avail.status_code == 200
    assert avail.json()["category"] == "library"
    assert "1 of 2" in avail.json()["answer"]

    due = client.post(
        "/api/assistant/ask",
        headers=headers,
        json={"question": "When should I return my issued book?"},
    )
    assert due.status_code == 200
    assert due.json()["category"] == "library"
    assert "29 Dec 2026" in due.json()["answer"]


def test_student_privacy_on_attendance_marks_and_books(client, lms_seed):
    """Another student must NEVER see testuser's attendance, marks, or issued books."""
    other_headers = auth_headers(client, "suman.jana@jiscollege.ac.in", "Student@123")

    att = client.get("/api/attendance/summary", headers=other_headers)
    assert att.status_code == 200
    assert att.json()["total_classes"] == 0

    res = client.get("/api/results", headers=other_headers)
    assert res.status_code == 200
    assert res.json() == []

    issues = client.get("/api/book-issues", headers=other_headers)
    assert issues.status_code == 200
    assert issues.json() == []

    ai_marks = client.post("/api/assistant/ask", headers=other_headers, json={"question": "What are my examination marks?"})
    assert "92" not in ai_marks.json()["answer"]
    assert "currently available for your account in smartcampus" in ai_marks.json()["answer"].lower()


def test_faculty_permissions_and_admin_only_guards(client, lms_seed):
    fac_headers = auth_headers(client, "faculty@jiscollege.ac.in", "Faculty@123")
    stu_headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")
    adm_headers = auth_headers(client, "admin@jiscollege.ac.in", "Admin@123")

    # Faculty CANNOT modify courses/timetables/books (admin-only)
    assert client.post("/api/books", headers=fac_headers, json={"title": "X", "total_copies": 1}).status_code == 403
    assert client.post("/api/courses", headers=stu_headers, json={"department_id": 1, "code": "BAD1", "title": "Bad", "semester": 1}).status_code == 403

    # Faculty CANNOT mark attendance/marks for another faculty's course
    assert client.post(
        "/api/attendance",
        headers=fac_headers,
        json={"student_id": lms_seed["stu_test_id"], "course_id": lms_seed["course_other_id"], "class_date": "2026-12-20", "status": "Present"},
    ).status_code == 403
    assert client.post(
        "/api/results",
        headers=fac_headers,
        json={"student_id": lms_seed["stu_test_id"], "course_id": lms_seed["course_other_id"], "internal_marks": 10, "exam_marks": 20},
    ).status_code == 403

    # Admin CAN create, edit, and deactivate a book
    b = client.post("/api/books", headers=adm_headers, json={"title": "Audit Book", "author": "Author", "total_copies": 3})
    assert b.status_code == 201
    bid = b.json()["id"]
    assert client.patch(f"/api/books/{bid}", headers=adm_headers, json={"total_copies": 5}).status_code == 200
    assert client.delete(f"/api/books/{bid}", headers=adm_headers).status_code == 200


def test_synthetic_data_warning_kept_even_with_groq_mock(client, lms_seed):
    """Even if Groq omits the disclaimer, assistant_service appends the synthetic demo notice."""
    def fake_groq_no_warning(self_client, url, headers, json):
        _u = (self_client, url, headers, json)
        return FakeGroqResp(200, {"choices": [{"message": {"content": "Your overall attendance is 80.0%."}}]})

    old_key = settings.GROQ_API_KEY
    settings.GROQ_API_KEY = "mock-key"
    try:
        with patch("backend.ai.groq_client.httpx.Client.post", new=fake_groq_no_warning):
            headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")
            res = client.post("/api/assistant/ask", headers=headers, json={"question": "Show my attendance percentage"})
    finally:
        settings.GROQ_API_KEY = old_key

    assert res.status_code == 200
    assert "80.0%" in res.json()["answer"]
    assert "synthetic demonstration" in res.json()["answer"].lower()
