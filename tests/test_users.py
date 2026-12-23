"""User management and role security tests."""
from tests.conftest import auth_headers


def test_student_cannot_list_all_users(client):
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.get("/api/users", headers=headers)
    assert res.status_code == 403


def test_admin_can_list_and_create_users(client):
    headers = auth_headers(client, "admin@jiscollege.ac.in", "Admin@123")
    res = client.get("/api/users", headers=headers)
    assert res.status_code == 200
    assert res.json()["total"] >= 5

    create_res = client.post(
        "/api/users",
        headers=headers,
        json={
            "full_name": "Created Faculty",
            "email": "created.fac@jiscollege.ac.in",
            "password": "Password@123",
            "role": "faculty",
        },
    )
    assert create_res.status_code == 201
    assert create_res.json()["role"] == "faculty"


def test_profile_update_cannot_change_role(client):
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    res = client.patch("/api/users/me", headers=headers, json={"full_name": "Sunith Konar", "role": "admin"})
    assert res.status_code == 200
    assert res.json()["role"] == "student"
