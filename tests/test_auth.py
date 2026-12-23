"""Authentication and authorization tests."""
from tests.conftest import auth_headers


def test_student_register_enforces_student_role(client):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Student",
            "email": "new.student@jiscollege.ac.in",
            "password": "Password@123",
            "role": "admin",  # Attempted privilege escalation must be ignored
        },
    )
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["user"]["role"] == "student"
    assert "access_token" in data


def test_login_valid_and_invalid(client):
    ok = client.post("/api/auth/login", json={"email": "student@jiscollege.ac.in", "password": "Student@123"})
    assert ok.status_code == 200
    assert ok.json()["user"]["role"] == "student"

    bad = client.post("/api/auth/login", json={"email": "student@jiscollege.ac.in", "password": "WrongPassword"})
    assert bad.status_code == 401


def test_protected_endpoint_rejects_unauthenticated(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 401


def test_logout_revokes_token(client):
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401
