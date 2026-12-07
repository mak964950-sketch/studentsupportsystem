from app import create_app
from cryptography.fernet import Fernet


def test_csrf_rejects_mutating_post_without_token(tmp_path):
    app = create_app({
        "TESTING": True,
        "APP_ENV": "testing",
        "SECRET_KEY": "csrf-test-secret",
        "FERNET_KEY": Fernet.generate_key().decode(),
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'csrf-app.db'}",
        "SQLALCHEMY_BINDS": {"audit": f"sqlite:///{tmp_path / 'csrf-audit.db'}"},
        "WTF_CSRF_ENABLED": True,
    })
    client = app.test_client()
    response = client.post("/auth/login", data={"email": "no@example.edu", "password": "anything"})
    assert response.status_code == 400


def test_security_headers_and_secure_cookie_flags(client, app):
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_production_refuses_missing_encryption_secret(monkeypatch, tmp_path):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("FERNET_KEY", raising=False)
    from app.config import Config

    # The environment check is authoritative; this exercises production setup without creating a DB.
    import pytest

    with pytest.raises(RuntimeError, match="SECRET_KEY and FERNET_KEY"):
        create_app({
            "APP_ENV": "production",
            "SECRET_KEY": Config.SECRET_KEY,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'prod.db'}",
            "SQLALCHEMY_BINDS": {"audit": f"sqlite:///{tmp_path / 'prod-audit.db'}"},
        })
