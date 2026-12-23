"""Admin-only authorization and CRUD tests for college_info and sports_results."""
from tests.conftest import auth_headers


def test_student_cannot_modify_college_info_or_sports(client):
    """Students must receive 403 Forbidden on admin-only college_info and sports routes."""
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")

    assert client.get("/api/college-info", headers=headers).status_code == 403
    assert client.post(
        "/api/college-info",
        headers=headers,
        json={"topic": "Unauthorized", "details": "Should be blocked"},
    ).status_code == 403

    assert client.get("/api/sports-results", headers=headers).status_code == 403
    assert client.post(
        "/api/sports-results",
        headers=headers,
        json={"game": "Chess", "result": "Blocked", "match_date": "2026-12-20"},
    ).status_code == 403


def test_admin_crud_college_info(client):
    """Admin can list seeded facts, add a new fact, edit it, and delete it."""
    headers = auth_headers(client, "admin@jiscollege.ac.in", "Admin@123")

    initial = client.get("/api/college-info", headers=headers)
    assert initial.status_code == 200
    assert len(initial.json()) >= 28

    created = client.post(
        "/api/college-info",
        headers=headers,
        json={"topic": "Test Office Hours", "details": "Monday to Friday 10 AM - 5 PM"},
    )
    assert created.status_code == 201
    item_id = created.json()["id"]

    updated = client.patch(
        f"/api/college-info/{item_id}",
        headers=headers,
        json={"topic": "Test Office Hours", "details": "Monday to Saturday 10 AM - 5 PM"},
    )
    assert updated.status_code == 200
    assert "Saturday" in updated.json()["details"]

    deleted = client.delete(f"/api/college-info/{item_id}", headers=headers)
    assert deleted.status_code == 200


def test_admin_crud_sports_results(client):
    """Admin can add, edit, list, and delete sports_results records."""
    headers = auth_headers(client, "admin@jiscollege.ac.in", "Admin@123")

    created = client.post(
        "/api/sports-results",
        headers=headers,
        json={
            "game": "Annual Football Cup",
            "result": "CSE Department won 2-1",
            "match_date": "2026-12-18",
        },
    )
    assert created.status_code == 201
    item_id = created.json()["id"]

    updated = client.patch(
        f"/api/sports-results/{item_id}",
        headers=headers,
        json={
            "game": "Annual Football Cup",
            "result": "CSE Department won 3-1",
            "match_date": "2026-12-18",
        },
    )
    assert updated.status_code == 200
    assert "3-1" in updated.json()["result"]

    listed = client.get("/api/sports-results", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) >= 1

    deleted = client.delete(f"/api/sports-results/{item_id}", headers=headers)
    assert deleted.status_code == 200
