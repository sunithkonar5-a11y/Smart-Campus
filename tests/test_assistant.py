"""AI Campus Assistant grounding, privacy, and fallback tests."""
from tests.conftest import auth_headers


def test_assistant_answers_with_verified_sources(client):
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "When is the next examination?"})
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "examination"
    assert len(data["sources"]) >= 1


def test_assistant_blocks_off_topic(client):
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "What is the weather and bitcoin price?"})
    assert res.status_code == 200
    assert res.json()["category"] == "off_topic"
    assert "only answer verified campus-related questions" in res.json()["answer"].lower()


def test_assistant_handles_unavailable_info(client):
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.post("/api/assistant/ask", headers=headers, json={"question": "zzxxyyqq nonexistent info"})
    assert res.status_code == 200
    assert "not available in smartcampus" in res.json()["answer"].lower()


def test_assistant_history_and_clear(client):
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    hist = client.get("/api/assistant/history", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) >= 1

    clr = client.delete("/api/assistant/history", headers=headers)
    assert clr.status_code == 200
    assert client.get("/api/assistant/history", headers=headers).json() == []
