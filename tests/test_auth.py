from app.extensions import db
from app.models import AuditEvent, StudentProfile, User


def test_student_registration_creates_hashed_account_and_profile(client, app):
    response = client.post("/auth/register", data={
        "name": "Sam Student", "email": "SAM@example.edu", "student_number": "N1001",
        "course": "Computing", "year_of_study": "Year 1", "phone": "",
        "password": "student-password-123", "confirm_password": "student-password-123",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"account is ready" in response.data
    with app.app_context():
        user = User.query.filter_by(email="sam@example.edu").one()
        assert user.role == "student"
        assert user.password_hash != "student-password-123"
        assert user.check_password("student-password-123")
        assert StudentProfile.query.filter_by(user_id=user.id).one().course == "Computing"


def test_invalid_login_is_generic_and_audited(client, app):
    response = client.post("/auth/login", data={"email": "missing@example.edu", "password": "wrong"})
    assert response.status_code == 200
    assert b"could not sign you in" in response.data
    with app.app_context():
        event = AuditEvent.query.filter_by(action="login_failed").one()
        assert event.event_type == "security"
        assert event.details == {"result": "failure"}
        assert "missing@example.edu" not in str(event.details)


def test_successful_login(client, app):
    from tests.conftest import make_user

    make_user(app, "student")
    response = client.post("/auth/login", data={"email": "student@example.edu", "password": "correct-horse-123"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Good to see you" in response.data


def test_registration_rejects_weak_password(client, app):
    response = client.post("/auth/register", data={
        "name": "Sam Student", "email": "sam@example.edu", "student_number": "N1001",
        "course": "Computing", "year_of_study": "Year 1", "password": "weak", "confirm_password": "weak",
    })
    assert response.status_code == 200
    with app.app_context():
        assert User.query.filter_by(email="sam@example.edu").first() is None
