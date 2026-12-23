"""Complaints privacy, submission, assignment, and timeline tests."""
from tests.conftest import auth_headers


def test_complaint_lifecycle_and_privacy(client):
    s1_headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    s2_headers = auth_headers(client, "suman.jana@jiscollege.ac.in", "Student@123")
    a_headers = auth_headers(client, "admin@jiscollege.ac.in", "Admin@123")
    f_headers = auth_headers(client, "faculty@jiscollege.ac.in", "Faculty@123")

    # Student 1 submits complaint
    create = client.post(
        "/api/complaints",
        headers=s1_headers,
        data={
            "title": "Lab AC not cooling",
            "category": "Laboratory",
            "description": "Air conditioning unit in Room B-202 is blowing warm air since morning.",
            "priority": "High",
        },
    )
    assert create.status_code == 201
    cid = create.json()["id"]

    # Student 2 CANNOT access Student 1's private complaint
    assert client.get(f"/api/complaints/{cid}", headers=s2_headers).status_code == 403

    # Admin assigns to faculty
    staff = client.get("/api/users/staff", headers=a_headers).json()
    fac = next(u for u in staff if u["email"] == "faculty@jiscollege.ac.in")
    assign = client.post(f"/api/complaints/{cid}/assign", headers=a_headers, json={"assigned_to_id": fac["id"]})
    assert assign.status_code == 200
    assert assign.json()["status"] == "Assigned"

    # Assigned faculty updates status to Resolved
    upd = client.patch(
        f"/api/complaints/{cid}/status",
        headers=f_headers,
        json={"status": "Resolved", "comment": "Maintenance team repaired the cooling unit."},
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "Resolved"
    assert len(upd.json()["updates"]) >= 3
