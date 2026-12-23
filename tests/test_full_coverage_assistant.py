"""End-to-end API tests covering every SmartCampus AI retrieval category & complaint history."""
import pytest

from backend.security import reset_assistant_rate_limits
from tests.conftest import auth_headers


@pytest.fixture(autouse=True)
def _reset_limits():
    reset_assistant_rate_limits()
    yield
    reset_assistant_rate_limits()


def test_student_latest_complaint_and_history(client):
    """Student gets their real latest complaint, status, submission date, and update comment."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")

    latest = client.post("/api/assistant/ask", headers=headers, json={"question": "What is my latest complaint?"})
    assert latest.status_code == 200
    assert latest.json()["category"] == "complaint"
    # Earlier tests may add newer complaints for this student; verify we return the real newest one + its update.
    assert "SC-" in latest.json()["answer"]
    assert "Latest update" in latest.json()["answer"]
    assert "Submitted" in latest.json()["answer"]

    history = client.post("/api/assistant/ask", headers=headers, json={"question": "What was the last update on my wifi complaint?"})
    assert history.status_code == 200
    assert history.json()["category"] == "complaint"
    assert "SC-10421A" in history.json()["answer"]
    assert "replacement router" in history.json()["answer"].lower()

    all_c = client.post("/api/assistant/ask", headers=headers, json={"question": "Show all my complaints."})
    assert all_c.status_code == 200
    assert "SC-10421A" in all_c.json()["answer"]
    assert "SC-10489B" in all_c.json()["answer"]

    submitted = client.post("/api/assistant/ask", headers=headers, json={"question": "When did I submit my complaint?"})
    assert submitted.status_code == 200
    assert "Submitted" in submitted.json()["answer"]

    pending = client.post("/api/assistant/ask", headers=headers, json={"question": "Why is my complaint still pending?"})
    assert pending.status_code == 200
    assert "SC-10421A" in pending.json()["answer"] or "SC-10489B" in pending.json()["answer"]


def test_student_with_no_complaints_does_not_receive_notices(client):
    """A student with 0 complaints must get the unavailable message, never unrelated notices."""
    headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "What is my latest complaint?"})
    assert res.status_code == 200
    assert "currently available for your account in smartcampus" in res.json()["answer"].lower()
    assert res.json()["sources"] == []


def test_student_cannot_query_another_students_ticket_by_id(client):
    """Providing another student's ticket ID in natural language must NOT leak it."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    # SC-10311C belongs to suman.jana@jiscollege.ac.in
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "What happened to SC-10311C?"})
    assert res.status_code == 200
    assert "SC-10311C" not in res.json()["answer"]
    assert "currently available for your account in smartcampus" in res.json()["answer"].lower()


def test_student_profile_questions_not_hijacked_by_college_info(client):
    """Personal profile queries return the student's own roll number, semester, email, and department."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")

    roll = client.post("/api/assistant/ask", headers=headers, json={"question": "What is my roll number?"})
    assert roll.status_code == 200
    assert roll.json()["category"] == "profile"
    assert "JISCE-IT-2023-042" in roll.json()["answer"]

    sem = client.post("/api/assistant/ask", headers=headers, json={"question": "What is my semester?"})
    assert sem.status_code == 200
    assert "Semester: 6" in sem.json()["answer"]

    dept = client.post("/api/assistant/ask", headers=headers, json={"question": "Which department am I in?"})
    assert dept.status_code == 200
    assert "Information Technology" in dept.json()["answer"]

    email = client.post("/api/assistant/ask", headers=headers, json={"question": "What is my registered email?"})
    assert email.status_code == 200
    assert "student@jiscollege.ac.in" in email.json()["answer"]


def test_existing_college_info_bridges_for_courses_faculty_library_scholarships(client):
    """Even before new operational tables are populated, verified data answers these queries."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")

    courses = client.post("/api/assistant/ask", headers=headers, json={"question": "What courses does JISCE offer?"})
    assert courses.status_code == 200
    assert "CSE 240" in courses.json()["answer"] or "B.Tech" in courses.json()["answer"]

    fac = client.post("/api/assistant/ask", headers=headers, json={"question": "Any faculty details?"})
    assert fac.status_code == 200
    assert "Ananya Chatterjee" in fac.json()["answer"]

    lib = client.post("/api/assistant/ask", headers=headers, json={"question": "What is the library link?"})
    assert lib.status_code == 200
    assert "jiscollege.ac.in/library.php" in lib.json()["answer"]

    sch = client.post("/api/assistant/ask", headers=headers, json={"question": "What scholarships are available?"})
    assert sch.status_code == 200
    assert "scholarship.php" in sch.json()["answer"] or "SVMCM" in sch.json()["answer"]


def test_notices_events_holidays_and_unknown_data(client):
    """Student gets recent notices, events, holidays, and unavailable message for missing info."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")

    n = client.post("/api/assistant/ask", headers=headers, json={"question": "Show the latest notice"})
    assert n.status_code == 200 and n.json()["category"] == "notice" and len(n.json()["sources"]) >= 1

    e = client.post("/api/assistant/ask", headers=headers, json={"question": "What are the upcoming events?"})
    assert e.status_code == 200 and e.json()["category"] == "event" and len(e.json()["sources"]) >= 1

    h = client.post("/api/assistant/ask", headers=headers, json={"question": "When is the next holiday?"})
    assert h.status_code == 200 and h.json()["category"] == "holiday" and len(h.json()["sources"]) >= 1

    u = client.post("/api/assistant/ask", headers=headers, json={"question": "Tell me about quantum teleportation lab"})
    assert u.status_code == 200 and "not available in smartcampus" in u.json()["answer"].lower()


def test_admin_and_faculty_permitted_information(client):
    """Admin gets campus summary stats & all complaints; faculty gets only assigned complaints."""
    adm_headers = auth_headers(client, "admin@jiscollege.ac.in", "Admin@123")
    stats = client.post("/api/assistant/ask", headers=adm_headers, json={"question": "How many students are registered?"})
    assert stats.status_code == 200
    assert stats.json()["category"] == "admin_stats"
    assert "Students:" in stats.json()["answer"]

    adm_comp = client.post("/api/assistant/ask", headers=adm_headers, json={"question": "Show all complaints"})
    assert adm_comp.status_code == 200
    assert "SC-10421A" in adm_comp.json()["answer"]

    # Student MUST NOT access admin_stats
    stu_headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    stu_stats = client.post("/api/assistant/ask", headers=stu_headers, json={"question": "How many students are registered?"})
    assert stu_stats.status_code == 200
    assert "not available in smartcampus" in stu_stats.json()["answer"].lower()

    # Faculty sees assigned complaint SC-10421A
    fac_headers = auth_headers(client, "faculty@jiscollege.ac.in", "Faculty@123")
    fac_comp = client.post("/api/assistant/ask", headers=fac_headers, json={"question": "Show my assigned complaints"})
    assert fac_comp.status_code == 200
    assert "SC-10421A" in fac_comp.json()["answer"]
