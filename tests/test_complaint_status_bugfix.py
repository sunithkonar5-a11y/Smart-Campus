"""Regression tests for exact complaint status query bugfix."""
from unittest.mock import patch

import pytest

from backend.config import settings
from backend.security import reset_assistant_rate_limits
from tests.conftest import auth_headers


class FakeGroqResponse:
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


def test_single_complaint_student_gets_exact_status(client):
    """Student with 1 complaint (suman.jana) receives exact ticket, status, and update without Groq."""
    headers = auth_headers(client, "suman.jana@jiscollege.ac.in", "Student@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "What is the status of my complaint?"})
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "complaint"
    assert data["mode"] == "verified_db"
    assert "SC-10311C" in data["answer"]
    assert "Resolved" in data["answer"]
    assert "Latest update" in data["answer"]
    assert len(data["sources"]) == 1


def test_multiple_complaints_student_never_gets_false_unavailable_even_if_groq_says_so(client):
    """Even if Groq is enabled and would return 'not available', multiple complaints are listed deterministically."""
    def fake_bad_groq(self_client, url, headers, json):
        _u = (self_client, url, headers, json)
        return FakeGroqResponse(
            200,
            {"choices": [{"message": {"content": "Sorry, this information is currently not available in SmartCampus."}}]},
        )

    old_key = settings.GROQ_API_KEY
    settings.GROQ_API_KEY = "mock-key"
    try:
        with patch("backend.ai.groq_client.httpx.Client.post", new=fake_bad_groq):
            headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
            res = client.post("/api/assistant/ask", headers=headers, json={"question": "What is the status of my complaint?"})
    finally:
        settings.GROQ_API_KEY = old_key

    assert res.status_code == 200
    data = res.json()
    assert "not available in smartcampus" not in data["answer"].lower()
    assert "SC-10421A" in data["answer"]
    assert "SC-10489B" in data["answer"]
    assert "Which complaint would you like more details about?" in data["answer"]
    assert data["mode"] == "verified_db"
    assert len(data["sources"]) >= 2


def test_zero_complaints_student_gets_unavailable_with_no_sources(client):
    """Student with 0 complaints (testuser) gets unavailable message and empty sources list."""
    headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "What is the status of my complaint?"})
    assert res.status_code == 200
    data = res.json()
    assert "currently available for your account in smartcampus" in data["answer"].lower()
    assert data["sources"] == []


def test_other_students_complaint_is_never_exposed(client):
    """Student cannot inspect another student's ticket by typing its ID."""
    headers = auth_headers(client, "testuser@jiscollege.ac.in", "Test@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "What is the status of SC-10421A?"})
    assert res.status_code == 200
    assert "SC-10421A" not in res.json()["answer"]
    assert "currently available for your account in smartcampus" in res.json()["answer"].lower()
    assert res.json()["sources"] == []


def test_complaint_status_works_when_groq_unavailable(client):
    """Complaint status query returns exact DB status when GROQ_API_KEY is empty."""
    old_key = settings.GROQ_API_KEY
    settings.GROQ_API_KEY = ""
    try:
        headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
        res = client.post("/api/assistant/ask", headers=headers, json={"question": "What is the status of my complaint?"})
    finally:
        settings.GROQ_API_KEY = old_key

    assert res.status_code == 200
    assert "SC-10421A" in res.json()["answer"]
    assert "In Progress" in res.json()["answer"]
    assert res.json()["mode"] == "verified_db"


def test_non_complaint_false_unavailable_from_groq_falls_back_to_db(client):
    """If Groq falsely says 'not available' despite valid college_info records, return the DB fallback."""
    def fake_false_unavailable(self_client, url, headers, json):
        _u = (self_client, url, headers, json)
        return FakeGroqResponse(
            200,
            {"choices": [{"message": {"content": "Sorry, this information is currently not available in SmartCampus."}}]},
        )

    old_key = settings.GROQ_API_KEY
    settings.GROQ_API_KEY = "mock-key"
    try:
        with patch("backend.ai.groq_client.httpx.Client.post", new=fake_false_unavailable):
            headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
            res = client.post("/api/assistant/ask", headers=headers, json={"question": "Who is the principal?"})
    finally:
        settings.GROQ_API_KEY = old_key

    assert res.status_code == 200
    assert "Partha Sarkar" in res.json()["answer"]
    assert res.json()["mode"] == "verified_db"
