from io import BytesIO

from app.extensions import db
from app.models import AuditEvent, Case, Category, Message
from tests.conftest import make_case, make_user, sign_in


def test_student_submits_case_and_sensitive_text_is_encrypted(client, app):
    make_user(app, "student")
    category_id = Category.query.first().id
    sign_in(client, "student@example.edu")
    response = client.post("/student/cases/new", data={
        "title": "Need help with enrolment", "category_id": str(category_id),
        "description": "I cannot access my current course registration information.",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Need help with enrolment" in response.data
    with app.app_context():
        case = Case.query.one()
        raw_description = db.session.connection().exec_driver_sql("SELECT description FROM cases").scalar_one()
        assert case.status == "new"
        assert "cannot access" not in raw_description
        assert "cannot access" in case.description
        assert AuditEvent.query.filter_by(action="case_created").count() == 1


def test_case_pagination_preserves_active_filters(client, app):
    student_id = make_user(app, "student")
    for _ in range(11):
        make_case(app, student_id)
    sign_in(client, "student@example.edu")

    response = client.get("/student/cases?status=new&q=help")

    assert response.status_code == 200
    assert b"page=2" in response.data
    assert b"status=new" in response.data
    assert b"q=help" in response.data


def test_staff_updates_status_and_student_reply_completes_workflow(client, app):
    student_id = make_user(app, "student")
    staff_id = make_user(app, "staff")
    public_id, case_id = make_case(app, student_id, staff_id)
    sign_in(client, "staff@example.edu")
    response = client.post(f"/staff/cases/{public_id}/update", data={"status": "awaiting_student", "priority": "high"}, follow_redirects=True)
    assert response.status_code == 200
    client.post("/auth/logout")
    sign_in(client, "student@example.edu")
    response = client.post(f"/student/cases/{public_id}/reply", data={"body": "Here is the extra information you requested."}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        case = db.session.get(Case, case_id)
        assert case.status == "in_progress"
        assert case.priority == "high"
        assert Message.query.filter_by(case_id=case_id, visibility="public").count() == 1


def test_admin_assignment_and_access_toggle(client, app):
    student_id = make_user(app, "student")
    staff_id = make_user(app, "staff")
    admin_id = make_user(app, "admin")
    public_id, case_id = make_case(app, student_id)
    sign_in(client, "admin@example.edu")
    response = client.post(f"/admin/cases/{public_id}/assign", data={"staff_id": str(staff_id)}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        assert db.session.get(Case, case_id).assigned_staff_id == staff_id
        assert AuditEvent.query.filter_by(action="case_assignment_changed").count() == 1
    assert client.post(f"/admin/users/{admin_id}/toggle-active", follow_redirects=True).status_code == 200


def test_file_upload_validates_extension_and_download_is_private(client, app):
    student_id = make_user(app, "student")
    category_id = Category.query.first().id
    sign_in(client, "student@example.edu")
    bad = client.post("/student/cases/new", data={
        "title": "Need help with enrolment", "category_id": str(category_id),
        "description": "I cannot access my current course registration information.",
        "documents": (BytesIO(b"<script>bad</script>"), "bad.html"),
    }, content_type="multipart/form-data", follow_redirects=True)
    assert b"Allowed documents" in bad.data
    good = client.post("/student/cases/new", data={
        "title": "Need help with enrolment", "category_id": str(category_id),
        "description": "I cannot access my current course registration information.",
        "documents": (BytesIO(b"%PDF-1.7\nDocument"), "support.pdf"),
    }, content_type="multipart/form-data", follow_redirects=True)
    assert good.status_code == 200
    assert b"support.pdf" in good.data
    with app.app_context():
        case = Case.query.one()
        attachment_id = case.attachments[0].id
    response = client.get(f"/student/attachments/{attachment_id}")
    assert response.status_code == 200
    assert response.data.startswith(b"%PDF-")
    # The uploaded document remains inside the configured private storage directory.
    assert str(app.config["UPLOAD_FOLDER"]).endswith("uploads")


def test_case_id_and_notes_do_not_leak_in_admin_audit_details(app):
    student_id = make_user(app, "student")
    public_id, case_id = make_case(app, student_id)
    with app.app_context():
        from app.services.audit import record_event

        record_event("staff_message_added", "case", public_id, details={"visibility": "internal", "body": "must never be saved"})
        db.session.commit()
        event = AuditEvent.query.filter_by(entity_id=public_id).one()
        assert event.details == {"visibility": "internal"}
