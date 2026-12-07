"""Application factory for the Student Support Case Management System."""

import base64
import hashlib
import os
import warnings
from pathlib import Path

from flask import Flask, redirect, request, url_for
from sqlalchemy.engine import URL

from app.config import Config
from app.extensions import csrf, db, limiter, login_manager


def _sqlite_url(path: Path) -> URL:
    return URL.create("sqlite", database=str(path))


def create_app(test_config=None):
    project_root = Path(__file__).resolve().parent.parent
    instance_path = project_root / "instance"
    instance_path.mkdir(parents=True, exist_ok=True)
    (instance_path / "uploads").mkdir(parents=True, exist_ok=True)

    app = Flask(__name__, instance_path=str(instance_path), instance_relative_config=True)
    app.config.from_object(Config)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL", _sqlite_url(instance_path / "application.db")
    )
    app.config["SQLALCHEMY_BINDS"] = {
        "audit": os.getenv("AUDIT_DATABASE_URL", _sqlite_url(instance_path / "audit.db"))
    }
    app.config["UPLOAD_FOLDER"] = str(instance_path / "uploads")

    if test_config:
        app.config.update(test_config)

    if app.config["APP_ENV"] == "production":
        if not os.getenv("SECRET_KEY") or not os.getenv("FERNET_KEY"):
            raise RuntimeError("SECRET_KEY and FERNET_KEY must be set in production.")
        if app.config["SECRET_KEY"] == Config.SECRET_KEY:
            raise RuntimeError("Set a unique SECRET_KEY in production.")
        app.config["SESSION_COOKIE_SECURE"] = True
        app.config["REMEMBER_COOKIE_SECURE"] = True
    elif not app.config.get("FERNET_KEY"):
        # A deterministic local key keeps a development database readable across restarts.
        warnings.warn(
            "FERNET_KEY is unset; using a development-only key derived from SECRET_KEY.",
            RuntimeWarning,
            stacklevel=2,
        )

    if app.config.get("FERNET_KEY"):
        fernet_key = app.config["FERNET_KEY"]
        try:
            from cryptography.fernet import Fernet

            Fernet(fernet_key.encode() if isinstance(fernet_key, str) else fernet_key)
        except (ValueError, TypeError) as exc:
            raise RuntimeError("FERNET_KEY is not a valid Fernet key.") from exc
        app.config["_FERNET_KEY_BYTES"] = (
            fernet_key.encode() if isinstance(fernet_key, str) else fernet_key
        )
    else:
        seed = app.config["SECRET_KEY"].encode("utf-8")
        app.config["_FERNET_KEY_BYTES"] = base64.urlsafe_b64encode(hashlib.sha256(seed).digest())

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    from app import models  # noqa: F401  Import models before registering schema commands.
    from app.admin import bp as admin_bp
    from app.auth import bp as auth_bp
    from app.main import bp as main_bp
    from app.staff import bp as staff_bp
    from app.student import bp as student_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(student_bp, url_prefix="/student")
    app.register_blueprint(staff_bp, url_prefix="/staff")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User

        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    @login_manager.unauthorized_handler
    def unauthorized():
        return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))

    @app.before_request
    def keep_session_limited():
        from flask import session

        session.permanent = True

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; "
            "script-src 'self' https://cdn.jsdelivr.net; "
            "img-src 'self' data:; font-src 'self' https://cdn.jsdelivr.net; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
        )
        return response

    register_cli_commands(app)
    return app


def register_cli_commands(app):
    import click

    from app.models import User
    from app.services.migrations import upgrade_databases
    from app.services.seed import seed_categories

    @app.cli.command("upgrade-db")
    def upgrade_db_command():
        """Apply versioned schema migrations to both SQLite databases."""
        with app.app_context():
            upgrade_databases()
            seed_categories()
        click.echo("Database migrations applied and categories are ready.")

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True, help="Administrator email address")
    @click.option("--name", prompt=True, help="Administrator display name")
    def create_admin_command(email, name):
        """Create an administrator without shipping a default password."""
        with app.app_context():
            existing = User.query.filter_by(email=email.strip().lower()).first()
            if existing:
                raise click.ClickException("An account with that email already exists.")
            password = click.prompt("Password (minimum 12 characters)", hide_input=True, confirmation_prompt=True)
            if len(password) < 12:
                raise click.ClickException("Password must be at least 12 characters.")
            admin = User(name=name.strip(), email=email.strip().lower(), role="admin", is_active=True)
            admin.set_password(password)
            db.session.add(admin)
            db.session.flush()
            from app.services.audit import record_event

            record_event("administrator_created", "user", admin.id, event_type="security", actor=admin)
            db.session.commit()
        click.echo("Administrator account created.")
