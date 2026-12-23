"""Notice management API tests."""
from tests.conftest import auth_headers


def test_student_can_read_notices_but_cannot_publish(client):
    s_headers = auth_headers(client, "student@jiscollege.ac.in", "Student@123")
    list_res = client.get("/api/notices", headers=s_headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] >= 1

    post_res = client.post(
        "/api/notices",
        headers=s_headers,
        data={"title": "Unauthorized Notice", "description": "Should fail with 403.", "category": "General"},
    )
    assert post_res.status_code == 403


def test_faculty_can_create_and_delete_own_notice(client):
    f_headers = auth_headers(client, "faculty@jiscollege.ac.in", "Faculty@123")
    create_res = client.post(
        "/api/notices",
        headers=f_headers,
        data={
            "title": "Pytest Lab Update",
            "description": "Laboratory schedule updated for verification testing.",
            "category": "Academic",
            "is_important": "false",
        },
    )
    assert create_res.status_code == 201
    notice_id = create_res.json()["id"]

    del_res = client.delete(f"/api/notices/{notice_id}", headers=f_headers)
    assert del_res.status_code == 200
