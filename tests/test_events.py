"""Events API tests."""
from datetime import datetime, timedelta, timezone

from tests.conftest import auth_headers


def test_list_upcoming_events(client):
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.get("/api/events?scope=upcoming", headers=headers)
    assert res.status_code == 200
    assert res.json()["total"] >= 1


def test_admin_create_and_delete_event(client):
    a_headers = auth_headers(client, "admin@jiscollege.ac.in", "Admin@123")
    event_time = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    create_res = client.post(
        "/api/events",
        headers=a_headers,
        json={
            "title": "Pytest Campus Seminar",
            "description": "Automated verification seminar event description.",
            "category": "Seminar",
            "event_date": event_time,
            "venue": "Seminar Hall A",
        },
    )
    assert create_res.status_code == 201
    event_id = create_res.json()["id"]
    assert client.delete(f"/api/events/{event_id}", headers=a_headers).status_code == 200
