from datetime import datetime, timezone
from pathlib import Path

from flask import abort, current_app, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user

from app.extensions import db
from app.forms import CaseForm, MessageForm, ProfileForm
from app.models import AuditEvent, Case, Category, Message
from app.security.decorators import roles_required
from app.services.audit import record_event
from app.services.cases import visible_case
from app.services.storage import UploadRejected, private_file_path, save_upload
from app.student import bp


def _case_events(case):
    events = AuditEvent.query.filter_by(entity_type="case", entity_id=case.public_id).order_by(AuditEvent.created_at.desc()).limit(200).all()
    visible = [event for event in events if event.details.get("visibility") != "internal"]
    return visible


@bp.get("/")
@roles_required("student")
def dashboard():
    query = Case.query.filter_by(student_id=current_user.id)
    cases = query.order_by(Case.updated_at.desc()).limit(6).all()
    counts = {
        "total": query.count(),
        "open": query.filter(Case.status != "closed").count(),
        "awaiting": query.filter_by(status="awaiting_student").count(),
        "closed": query.filter_by(status="closed").count(),
    }
    return render_template("student/dashboard.html", cases=cases, counts=counts)


@bp.get("/cases")
@roles_required("student")
def cases():
    query = Case.query.filter_by(student_id=current_user.id)
    status = request.args.get("status", "")
    search = request.args.get("q", "").strip()[:100]
    if status in {"new", "in_progress", "awaiting_student", "closed"}:
        query = query.filter_by(status=status)
    if search:
        query = query.filter(Case.title.ilike(f"%{search}%"))
    pagination = query.order_by(Case.updated_at.desc()).paginate(page=request.args.get("page", 1, type=int), per_page=10, error_out=False)
    return render_template("student/cases.html", pagination=pagination, status=status, search=search)


@bp.route("/cases/new", methods=["GET", "POST"])
@roles_required("student")
def new_case():
    form = CaseForm()
    categories = Category.query.filter_by(is_active=True).order_by(Category.name).all()
    form.category_id.choices = [(category.id, category.name) for category in categories]
    if form.validate_on_submit():
        category = Category.query.filter_by(id=form.category_id.data, is_active=True).first()
        if not category:
            abort(400)
        case = Case(
            title=form.title.data.strip(),
            description=form.description.data.strip(),
            student=current_user,
            category=category,
            status="new",
            priority="normal",
        )
        db.session.add(case)
        db.session.flush()
        record_event("case_created", "case", case.public_id, details={"status": case.status, "category": category.name})
        paths = []
        try:
            uploads = [f for f in request.files.getlist("documents") if f and f.filename]
            if len(uploads) > 3:
                raise UploadRejected("You can attach up to three documents to a support request.")
            for upload in uploads:
                _attachment, path = save_upload(upload, case, current_user)
                paths.append(path)
            db.session.commit()
        except (UploadRejected, OSError) as exc:
            db.session.rollback()
            for path in paths:
                Path(path).unlink(missing_ok=True)
            flash(str(exc) if isinstance(exc, UploadRejected) else "The document could not be stored.", "danger")
            return render_template("student/new_case.html", form=form)
        flash("Your support request has been submitted.", "success")
        return redirect(url_for("student.case_detail", public_id=case.public_id))
    return render_template("student/new_case.html", form=form)


@bp.get("/cases/<public_id>")
@roles_required("student")
def case_detail(public_id):
    case = visible_case(public_id, current_user)
    messages = Message.query.filter_by(case_id=case.id, visibility="public").order_by(Message.created_at.asc()).all()
    form = MessageForm()
    return render_template("student/case_detail.html", case=case, messages=messages, form=form, events=_case_events(case))


@bp.post("/cases/<public_id>/reply")
@roles_required("student")
def reply(public_id):
    case = visible_case(public_id, current_user)
    form = MessageForm()
    if case.status == "closed":
        flash("This request is closed. Reopen it before sending a reply.", "warning")
    elif form.validate_on_submit():
        db.session.add(Message(case=case, author=current_user, body=form.body.data.strip(), visibility="public"))
        if case.status == "awaiting_student":
            old_status = case.status
            case.status = "in_progress"
            record_event("case_status_changed", "case", case.public_id, details={"from": old_status, "to": case.status})
        case.updated_at = datetime.now(timezone.utc)
        record_event("student_message_added", "case", case.public_id, details={"visibility": "public"})
        db.session.commit()
        flash("Your reply has been added.", "success")
    return redirect(url_for("student.case_detail", public_id=case.public_id))


@bp.post("/cases/<public_id>/reopen")
@roles_required("student")
def reopen(public_id):
    case = visible_case(public_id, current_user)
    if case.status == "closed":
        case.status = "in_progress"
        case.closed_at = None
        case.updated_at = datetime.now(timezone.utc)
        record_event("case_reopened", "case", case.public_id, details={"from": "closed", "to": case.status})
        db.session.commit()
        flash("Your support request has been reopened.", "success")
    return redirect(url_for("student.case_detail", public_id=case.public_id))


@bp.route("/profile", methods=["GET", "POST"])
@roles_required("student")
def profile():
    form = ProfileForm()
    if request.method == "GET":
        form.name.data = current_user.name
        form.course.data = current_user.profile.course
        form.year_of_study.data = current_user.profile.year_of_study
        form.phone.data = current_user.profile.phone
    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        current_user.profile.course = form.course.data.strip()
        current_user.profile.year_of_study = form.year_of_study.data.strip()
        current_user.profile.phone = (form.phone.data or "").strip() or None
        record_event("student_profile_updated", "user", current_user.id, event_type="audit")
        db.session.commit()
        flash("Your profile has been updated.", "success")
        return redirect(url_for("student.profile"))
    return render_template("student/profile.html", form=form)


@bp.get("/attachments/<int:attachment_id>")
@roles_required("student")
def download_attachment(attachment_id):
    from app.models import Attachment

    attachment = Attachment.query.get_or_404(attachment_id)
    if attachment.case.student_id != current_user.id:
        abort(404)
    try:
        path = private_file_path(attachment.stored_name)
    except FileNotFoundError:
        abort(404)
    record_event("attachment_downloaded", "attachment", attachment.id)
    db.session.commit()
    return send_file(path, as_attachment=True, download_name=attachment.original_name, mimetype="application/octet-stream", conditional=True)
