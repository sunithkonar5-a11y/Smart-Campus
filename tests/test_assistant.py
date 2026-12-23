"""Tests for the upgraded Groq AI Campus Assistant, retrieval, privacy, and fallback."""
from datetime import date
from unittest.mock import patch

from backend.config import settings
from backend.database import SessionLocal
from backend.models.campus_info import SportsResult
from backend.models.complaint import Complaint, ComplaintStatus
from backend.models.user import User
from tests.conftest import auth_headers


# Named helper class used when mocking httpx.Client so no real Groq request is sent.
class FakeGroqResponse:
    def __init__(self, status_code: int, json_body: dict):
        self.status_code = status_code
        self._json_body = json_body

    def json(self) -> dict:
        return self._json_body


def test_assistant_principal_question_uses_college_info(client):
    """Principal questions must search college_info and return the verified name."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "Who is the principal?"})
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "college_info"
    assert "Partha Sarkar" in data["answer"]
    assert len(data["sources"]) >= 1
    assert data["sources"][0]["title"] == "Principal"


def test_assistant_location_question_uses_college_info(client):
    """Location questions must search college_info and return the verified Kalyani address."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "Where is the college located?"})
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "college_info"
    assert "Kalyani" in data["answer"]
    assert "741235" in data["answer"]


def test_assistant_contact_question_uses_college_info(client):
    """Contact questions must search college_info and return phone numbers."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "What is the contact number?"})
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "college_info"
    assert "033 2582 2138" in data["answer"]


def test_assistant_sports_who_won_question(client):
    """Sports questions including 'who won' must query sports_results instead of being blocked."""
    # Insert one temporary sports result directly into the test database.
    db = SessionLocal()
    try:
        db.add(
            SportsResult(
                game="Inter-Dept Cricket Final",
                result="IT Department won by 15 runs",
                match_date=date(2026, 12, 20),
            )
        )
        db.commit()
    finally:
        db.close()

    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.post(
        "/api/assistant/ask",
        headers=headers,
        json={"question": "Who won the cricket match?"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "sports"
    assert "IT Department won by 15 runs" in data["answer"]
    assert data["sources"][0]["type"] == "Sports Result"


def test_assistant_handles_unknown_question(client):
    """Questions with no matching record must clearly say info is not available."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.post(
        "/api/assistant/ask",
        headers=headers,
        json={"question": "zzxxyyqq nonexistent topic"},
    )
    assert res.status_code == 200
    assert "not available in smartcampus" in res.json()["answer"].lower()


def test_assistant_blocks_off_topic(client):
    """Unrelated general-knowledge questions remain blocked by policy guard."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.post(
        "/api/assistant/ask",
        headers=headers,
        json={"question": "What is the weather and bitcoin price?"},
    )
    assert res.status_code == 200
    assert res.json()["category"] == "off_topic"


def test_assistant_complaint_privacy_between_students(client):
    """A student asking the assistant about complaints must NEVER see another student's ticket."""
    db = SessionLocal()
    try:
        student_one = db.query(User).filter(User.email == "student@jiscollege.ac.in").first()
        student_two = db.query(User).filter(User.email == "suman.jana@jiscollege.ac.in").first()
        assert student_one is not None
        assert student_two is not None
        db.add(
            Complaint(
                ticket_number="SC-PRIV99",
                title="Private Hostel Lock Issue",
                category="Hostel",
                description="My personal hostel room lock is stuck.",
                status=ComplaintStatus.SUBMITTED,
                priority="High",
                student_id=student_one.id,
            )
        )
        db.commit()
        other_email = student_two.email
    finally:
        db.close()

    headers_student_two = auth_headers(client, other_email, "Student@123")
    res = client.post(
        "/api/assistant/ask",
        headers=headers_student_two,
        json={"question": "What is the status of my complaint?"},
    )
    assert res.status_code == 200
    assert "SC-PRIV99" not in res.json()["answer"]
    assert "Private Hostel Lock Issue" not in res.json()["answer"]


def test_assistant_uses_mocked_groq_with_low_reasoning(client):
    """Mock Groq HTTP call to verify model, reasoning_effort, and max_completion_tokens."""
    captured_payload = {}

    def fake_post(self_client, url, headers, json):
        _unused = (self_client, headers)
        captured_payload["url"] = url
        captured_payload["body"] = json
        return FakeGroqResponse(
            200,
            {
                "choices": [
                    {
                        "message": {
                            "content": "The Principal of JIS College of Engineering is Prof. (Dr.) Partha Sarkar."
                        }
                    }
                ]
            },
        )

    old_key = settings.GROQ_API_KEY
    settings.GROQ_API_KEY = "test-mock-groq-key"
    try:
        with patch("backend.ai.groq_client.httpx.Client.post", new=fake_post):
            headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
            res = client.post(
                "/api/assistant/ask",
                headers=headers,
                json={"question": "Who is the principal?"},
            )
    finally:
        settings.GROQ_API_KEY = old_key

    assert res.status_code == 200
    data = res.json()
    assert data["mode"] == "groq_verified"
    assert "Partha Sarkar" in data["answer"]
    assert captured_payload["body"]["model"] == "openai/gpt-oss-120b"
    assert captured_payload["body"]["reasoning_effort"] == "low"
    assert captured_payload["body"]["max_completion_tokens"] >= 1000
    # Verify only the relevant Principal record was sent (not all 28 college_info rows).
    user_message = captured_payload["body"]["messages"][1]["content"]
    assert "Partha Sarkar" in user_message
    assert "9.5 LPA" not in user_message


def test_assistant_falls_back_on_groq_rate_limit(client):
    """When Groq returns HTTP 429, the assistant must fall back to the verified DB reply."""
    def fake_rate_limit_post(self_client, url, headers, json):
        _unused = (self_client, url, headers, json)
        return FakeGroqResponse(429, {"error": {"message": "Rate limit exceeded"}})

    old_key = settings.GROQ_API_KEY
    settings.GROQ_API_KEY = "test-mock-groq-key"
    try:
        with patch("backend.ai.groq_client.httpx.Client.post", new=fake_rate_limit_post):
            headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
            res = client.post(
                "/api/assistant/ask",
                headers=headers,
                json={"question": "Who is the principal?"},
            )
    finally:
        settings.GROQ_API_KEY = old_key

    assert res.status_code == 200
    data = res.json()
    assert data["mode"] == "verified_db"
    assert "Partha Sarkar" in data["answer"]


def test_assistant_history_and_clear(client):
    """Authenticated user can read and clear their own assistant history."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    hist = client.get("/api/assistant/history", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) >= 1

    clr = client.delete("/api/assistant/history", headers=headers)
    assert clr.status_code == 200
    assert client.get("/api/assistant/history", headers=headers).json() == []
