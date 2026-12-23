"""Academic records API tests."""
from tests.conftest import auth_headers


def test_list_and_filter_academics(client):
    s_headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.get("/api/academics?category=Examination+Schedule", headers=s_headers)
    assert res.status_code == 200
    assert res.json()["total"] >= 1


def test_admin_create_delete_academic(client):
    a_headers = auth_headers(client, "admin@jiscollege.ac.in", "Admin@123")
    create = client.post(
        "/api/academics",
        headers=a_headers,
        json={
            "title": "Test Holiday Announcement",
            "category": "Holiday",
            "description": "Campus holiday record created by pytest.",
            "event_date": "2026-12-25",
        },
    )
    assert create.status_code == 201
    rid = create.json()["id"]
    assert client.delete(f"/api/academics/{rid}", headers=a_headers).status_code == 200
