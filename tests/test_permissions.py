from app.extensions import db
from app.models import Message
from tests.conftest import make_case, make_user, sign_in


def test_student_cannot_open_another_students_case(client, app):
    owner_id = make_user(app, "student", "owner@example.edu")
    make_user(app, "student", "other@example.edu")
    public_id, _ = make_case(app, owner_id)
    sign_in(client, "other@example.edu")
    response = client.get(f"/student/cases/{public_id}")
    assert response.status_code == 404


def test_staff_can_only_open_assigned_cases(client, app):
    student_id = make_user(app, "student")
    staff_id = make_user(app, "staff")
    other_staff_id = make_user(app, "staff", "staff2@example.edu")
    public_id, _ = make_case(app, student_id, staff_id)
    sign_in(client, "staff2@example.edu")
    assert client.get(f"/staff/cases/{public_id}").status_code == 404
    assert client.get("/admin/").status_code == 403


def test_student_cannot_create_internal_message(client, app):
    student_id = make_user(app, "student")
    public_id, case_id = make_case(app, student_id)
    sign_in(client, "student@example.edu")
    response = client.post(f"/student/cases/{public_id}/reply", data={"body": "A public reply from the student."}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        message = Message.query.filter_by(case_id=case_id).one()
        assert message.visibility == "public"
        assert message.author.role == "student"


def test_internal_staff_note_is_hidden_from_student(client, app):
    student_id = make_user(app, "student")
    staff_id = make_user(app, "staff")
    public_id, case_id = make_case(app, student_id, staff_id)
    sign_in(client, "staff@example.edu")
    response = client.post(f"/staff/cases/{public_id}/reply", data={"body": "Confidential staff-only note.", "visibility": "internal"}, follow_redirects=True)
    assert response.status_code == 200
    client.post("/auth/logout")
    sign_in(client, "student@example.edu")
    page = client.get(f"/student/cases/{public_id}")
    assert page.status_code == 200
    assert b"Confidential staff-only note" not in page.data
    with app.app_context():
        note = Message.query.filter_by(case_id=case_id).one()
        assert note.visibility == "internal"
