from urllib.parse import urljoin, urlparse

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from sqlalchemy import func

from app.auth import bp
from app.extensions import db, limiter
from app.forms import LoginForm, RegistrationForm
from app.models import StudentProfile, User
from app.services.audit import record_event, record_login_attempt


def _safe_next(target):
    if not target:
        return False
    host = urlparse(request.host_url)
    redirect_target = urlparse(urljoin(request.host_url, target))
    return redirect_target.scheme in {"http", "https"} and host.netloc == redirect_target.netloc


@bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    form = RegistrationForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        duplicate = User.query.filter(func.lower(User.email) == email).first()
        duplicate_number = StudentProfile.query.filter_by(student_number=form.student_number.data.strip()).first()
        if duplicate or duplicate_number:
            flash("An account already uses that email address or student number.", "danger")
        else:
            user = User(name=form.name.data.strip(), email=email, role="student", is_active=True)
            user.set_password(form.password.data)
            user.profile = StudentProfile(
                student_number=form.student_number.data.strip(),
                course=form.course.data.strip(),
                year_of_study=form.year_of_study.data.strip(),
                phone=(form.phone.data or "").strip() or None,
            )
            db.session.add(user)
            db.session.flush()
            record_event("student_registered", "user", user.id, event_type="security", actor=user)
            db.session.commit()
            flash("Your student account is ready. Sign in to continue.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter(func.lower(User.email) == email).first()
        if user and user.is_active and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data, fresh=True)
            record_login_attempt(email, True, user)
            db.session.commit()
            next_url = request.args.get("next")
            return redirect(next_url if _safe_next(next_url) else url_for("main.index"))
        record_login_attempt(email, False)
        db.session.commit()
        flash("We could not sign you in with those details.", "danger")
    return render_template("auth/login.html", form=form)


@bp.post("/logout")
def logout():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    record_event("logout", "authentication", current_user.id, event_type="security")
    db.session.commit()
    logout_user()
    flash("You have signed out.", "info")
    return redirect(url_for("auth.login"))
