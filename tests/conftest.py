import pytest
from cryptography.fernet import Fernet

from app import create_app
from app.extensions import db
from app.models import Case, Category, StudentProfile, User
from app.services.migrations import upgrade_databases
from app.services.seed import seed_categories


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "APP_ENV": "testing",
        "SECRET_KEY": "test-key-that-is-not-used-outside-tests",
        "FERNET_KEY": Fernet.generate_key().decode(),
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'application.db'}",
        "SQLALCHEMY_BINDS": {"audit": f"sqlite:///{tmp_path / 'audit.db'}"},
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "WTF_CSRF_ENABLED": False,
        "RATELIMIT_ENABLED": False,
        "MAX_CONTENT_LENGTH": 16 * 1024 * 1024,
    })
    with app.app_context():
        upgrade_databases()
        seed_categories()
    with app.app_context():
        yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.metadatas["audit"].drop_all(bind=db.engines["audit"])


@pytest.fixture
def client(app):
    return app.test_client()


def make_user(app, role, email=None, name=None):
    email = email or f"{role}@example.edu"
    name = name or role.title()
    user = User(name=name, email=email, role=role, is_active=True)
    user.set_password("correct-horse-123")
    if role == "student":
        user.profile = StudentProfile(student_number=f"S-{email.split('@')[0]}", course="Computing", year_of_study="Year 2", phone="+44123456789")
    with app.app_context():
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
        return user.id


def make_case(app, student_id, staff_id=None, status="new"):
    with app.app_context():
        category = Category.query.filter_by(is_active=True).first()
        case = Case(title="Help with my course", description="I need some support with my module.", student_id=student_id, assigned_staff_id=staff_id, category_id=category.id, status=status, priority="normal")
        db.session.add(case)
        db.session.commit()
        return case.public_id, case.id


def sign_in(client, email):
    response = client.post("/auth/login", data={"email": email, "password": "correct-horse-123"}, follow_redirects=True)
    assert response.status_code == 200
    return response
