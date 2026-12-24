"""Comprehensive authentication, registration, RBAC, and security tests."""
from datetime import timedelta
from pathlib import Path

import pytest

from backend.database import SessionLocal
from backend.models.user import User, UserRole
from backend.security import create_access_token, hash_password, reset_login_rate_limits
from tests.conftest import auth_headers


@pytest.fixture(autouse=True)
def _reset_auth_limits():
    reset_login_rate_limits()
    yield
    reset_login_rate_limits()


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
    assert "password_hash" not in data["user"]
    assert "access_token" in data

    # Attempting faculty role must also never escalate
    res_fac = client.post(
        "/api/auth/register",
        json={
            "full_name": "Attempt Faculty",
            "email": "attempt.faculty@jiscollege.ac.in",
            "password": "Password@123",
            "role": "faculty",
        },
    )
    assert res_fac.status_code == 201
    assert res_fac.json()["user"]["role"] == "student"


def test_all_three_roles_login_and_uppercase_trim(client):
    cases = [
        ("student@jiscollege.ac.in", "Student@123", "student"),
        ("faculty@jiscollege.ac.in", "Faculty@123", "faculty"),
        ("admin@jiscollege.ac.in", "Admin@123", "admin"),
        ("  STUDENT@JISCOLLEGE.AC.IN  ", "Student@123", "student"),
        ("  Faculty@JISCollege.ac.in ", "Faculty@123", "faculty"),
        (" ADMIN@JISCOLLEGE.AC.IN ", "Admin@123", "admin"),
    ]
    for email, password, expected_role in cases:
        res = client.post("/api/auth/login", json={"email": email, "password": password})
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["user"]["role"] == expected_role
        assert body["user"]["email"] == email.strip().lower()
        assert "password_hash" not in body["user"]


def test_login_valid_and_invalid(client):
    ok = client.post("/api/auth/login", json={"email": "student@jiscollege.ac.in", "password": "Student@123"})
    assert ok.status_code == 200
    assert ok.json()["user"]["role"] == "student"

    bad = client.post("/api/auth/login", json={"email": "student@jiscollege.ac.in", "password": "WrongPassword"})
    assert bad.status_code == 401

    malformed = client.post("/api/auth/login", json={"email": "not-an-email", "password": "Password@123"})
    assert malformed.status_code == 422


def test_duplicate_registration_and_blank_password(client):
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Duplicate User",
            "email": "STUDENT@JISCOLLEGE.AC.IN",
            "password": "Password@123",
        },
    )
    assert dup.status_code == 409

    blank_pw = client.post(
        "/api/auth/register",
        json={
            "full_name": "Blank Pass",
            "email": "blank.pass@gmail.com",
            "password": "      ",
        },
    )
    assert blank_pw.status_code == 422

    bad_email = client.post(
        "/api/auth/register",
        json={
            "full_name": "Bad Email",
            "email": "invalid-email",
            "password": "Password@123",
        },
    )
    assert bad_email.status_code == 422


def test_full_registration_to_logout_flow_with_bcrypt(client):
    email = "e2e.student.flow@gmail.com"
    plain_pw = "StrongPass@99"
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "E2E Flow Student",
            "email": "  E2E.Student.Flow@GMAIL.COM  ",
            "password": plain_pw,
            "roll_number": "JISCE-E2E-999",
            "semester": 4,
        },
    )
    assert reg.status_code == 201, reg.text
    assert reg.json()["user"]["email"] == email
    assert reg.json()["user"]["role"] == "student"

    db = SessionLocal()
    try:
        saved = db.query(User).filter(User.email == email).first()
        assert saved is not None
        assert saved.password_hash != plain_pw
        assert saved.password_hash.startswith("$2")
        assert saved.role == UserRole.STUDENT
    finally:
        db.close()

    login = client.post("/api/auth/login", json={"email": email.upper(), "password": plain_pw})
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == email

    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_expired_jwt_and_role_guards(client):
    expired = create_access_token(1, "admin", expires_delta=timedelta(seconds=-10))
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    stu_headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    fac_headers = auth_headers(client, "faculty@jiscollege.ac.in", "Faculty@123")
    adm_headers = auth_headers(client, "admin@jiscollege.ac.in", "Admin@123")

    # Students and faculty cannot create users or access admin-only user list
    assert client.get("/api/users", headers=stu_headers).status_code == 403
    assert client.post(
        "/api/users",
        headers=stu_headers,
        json={"full_name": "X", "email": "x1@jiscollege.ac.in", "password": "Password@123", "role": "admin"},
    ).status_code == 403
    assert client.post(
        "/api/users",
        headers=fac_headers,
        json={"full_name": "Y", "email": "y1@jiscollege.ac.in", "password": "Password@123", "role": "faculty"},
    ).status_code == 403
    assert client.get("/api/users", headers=adm_headers).status_code == 200


def test_deactivated_account_is_blocked(client):
    db = SessionLocal()
    try:
        user = User(
            full_name="Inactive Student",
            email="inactive.auth@gmail.com",
            password_hash=hash_password("Inactive@123"),
            role=UserRole.STUDENT,
            is_active=False,
        )
        db.add(user)
        db.commit()
    finally:
        db.close()

    res = client.post("/api/auth/login", json={"email": "inactive.auth@gmail.com", "password": "Inactive@123"})
    assert res.status_code == 403


def test_login_rate_limiting_returns_429(client):
    for _ in range(10):
        r = client.post("/api/auth/login", json={"email": "student@jiscollege.ac.in", "password": "WrongPassword"})
        assert r.status_code == 401
    blocked = client.post("/api/auth/login", json={"email": "student@jiscollege.ac.in", "password": "WrongPassword"})
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_protected_endpoint_rejects_unauthenticated(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 401


def test_logout_revokes_token(client):
    headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_direct_faculty_and_admin_registration_flow(client):
    """Faculty and Admin direct registration work with Gmail/phone/name without invite codes."""
    r_fac = client.post(
        "/api/auth/register-faculty",
        json={
            "full_name": "Prof. Gmail Teacher",
            "email": "  Prof.Gmail.Teacher@GMAIL.COM ",
            "phone": "+91 9876543210",
            "password": "Password@123",
            "designation": "Assistant Professor",
        },
    )
    assert r_fac.status_code == 201, r_fac.text
    assert r_fac.json()["user"]["role"] == "faculty"
    assert r_fac.json()["user"]["email"] == "prof.gmail.teacher@gmail.com"

    # Duplicate rejected
    r_dup = client.post(
        "/api/auth/register-faculty",
        json={"full_name": "Dup", "email": "prof.gmail.teacher@gmail.com", "password": "Password@123"},
    )
    assert r_dup.status_code == 409

    # Direct admin registration works with Gmail
    r_adm = client.post(
        "/api/auth/register-admin",
        json={
            "full_name": "Demo Admin User",
            "email": "demo.admin.user@gmail.com",
            "phone": "+91 9876543211",
            "password": "Password@123",
        },
    )
    assert r_adm.status_code == 201, r_adm.text
    assert r_adm.json()["user"]["role"] == "admin"

    # Both can log in cleanly afterward
    assert client.post("/api/auth/login", json={"email": "prof.gmail.teacher@gmail.com", "password": "Password@123"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "demo.admin.user@gmail.com", "password": "Password@123"}).status_code == 200


def test_login_html_restores_demo_autofill_buttons():
    html = Path("frontend/login.html").read_text(encoding="utf-8")
    assert "fill-demo" in html
    assert "student@jiscollege.ac.in" in html
    assert "faculty@jiscollege.ac.in" in html
    assert "admin@jiscollege.ac.in" in html
    assert "testuser@jiscollege.ac.in" in html
