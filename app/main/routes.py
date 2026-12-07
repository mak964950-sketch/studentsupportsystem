from flask import abort, redirect, render_template, url_for
from flask_login import current_user

from app.main import bp


@bp.get("/")
def index():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    endpoint = {"student": "student.dashboard", "staff": "staff.dashboard", "admin": "admin.dashboard"}.get(current_user.role)
    if not endpoint:
        abort(403)
    return redirect(url_for(endpoint))


@bp.get("/health")
def health():
    return {"status": "ok"}


@bp.app_errorhandler(403)
def forbidden(_error):
    return render_template("errors/403.html"), 403


@bp.app_errorhandler(404)
def not_found(_error):
    return render_template("errors/404.html"), 404


@bp.app_errorhandler(413)
def too_large(_error):
    return render_template("errors/413.html"), 413
