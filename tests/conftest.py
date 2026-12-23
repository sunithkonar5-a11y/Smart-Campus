"""Shared pytest fixtures using an isolated temporary SQLite database."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

if "SMARTCAMPUS_TEST_DB_SET" not in os.environ:
    _TMP_DIR = Path(tempfile.mkdtemp(prefix="smartcampus_test_"))
    _TEST_DB_PATH = _TMP_DIR / "test_smartcampus.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"
    os.environ["GROQ_API_KEY"] = ""
    os.environ["SMARTCAMPUS_TEST_DB_SET"] = "1"

from backend import models  # noqa: E402, F401
from backend.database import Base, SessionLocal, engine  # noqa: E402
from backend.main import _seed_database, app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    from backend.main import _seed_database, seed_college_info
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        _seed_database(db)
        seed_college_info(db)
    finally:
        db.close()
    yield
    engine.dispose()


@pytest.fixture()
def client():
    return TestClient(app)


def login_token(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def auth_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    token = login_token(client, email, password)
    return {"Authorization": f"Bearer {token}"}
