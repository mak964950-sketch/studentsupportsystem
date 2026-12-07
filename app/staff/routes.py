from datetime import datetime, timezone

from flask import abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user

from app.extensions import db
from app.forms import CaseUpdateForm, MessageForm, StaffMessageForm
from app.models import AuditEvent, Attachment, Case, Message
from app.security.decorators import roles_required
from app.services.audit import record_event
from app.services.cases import visible_case
from app.services.storage import private_file_path
from app.staff import bp


@bp.get("/")
@roles_required("staff")
def dashboard():
    query = Case.query.filter_by(assigned_staff_id=current_user.id)
    counts = {
        "assigned": query.filter(Case.status != "closed").count(),
        "new": query.filter_by(status="new").count(),
        "awaiting": query.filter_by(status="awaiting_student").count(),
        "closed": query.filter_by(status="closed").count(),
    }
    cases = query.order_by(Case.updated_at.desc()).limit(8).all()
    return render_template("staff/dashboard.html", counts=counts, cases=cases)


@bp.get("/cases")
@roles_required("staff")
def cases():
    query = Case.query.filter_by(assigned_staff_id=current_user.id)
    status = request.args.get("status", "")
    search = request.args.get("q", "").strip()[:100]
    if status in {"new", "in_progress", "awaiting_student", "closed"}:
        query = query.filter_by(status=status)
    if search:
        query = query.filter(Case.title.ilike(f"%{search}%"))
    pagination = query.order_by(Case.updated_at.desc()).paginate(page=request.args.get("page", 1, type=int), per_page=10, error_out=False)
    return render_template("staff/cases.html", pagination=pagination, status=status, search=search)


@bp.get("/cases/<public_id>")
@roles_required("staff")
def case_detail(public_id):
    case = visible_case(public_id, current_user)
    messages = Message.query.filter_by(case_id=case.id).order_by(Message.created_at.asc()).all()
    update_form = CaseUpdateForm(status=case.status, priority=case.priority)
    reply_form = StaffMessageForm()
    events = AuditEvent.query.filter_by(entity_type="case", entity_id=case.public_id).order_by(AuditEvent.created_at.desc()).limit(200).all()
    return render_template("staff/case_detail.html", case=case, messages=messages, update_form=update_form, reply_form=reply_form, request_form=MessageForm(), events=events)


@bp.post("/cases/<public_id>/update")
@roles_required("staff")
def update_case(public_id):
    case = visible_case(public_id, current_user)
    form = CaseUpdateForm()
    if form.validate_on_submit():
        old_status, old_priority = case.status, case.priority
        case.status, case.priority = form.status.data, form.priority.data
        case.closed_at = datetime.now(timezone.utc) if case.status == "closed" else None
        case.updated_at = datetime.now(timezone.utc)
        if old_status != case.status:
            record_event("case_status_changed", "case", case.public_id, details={"from": old_status, "to": case.status})
        if old_priority != case.priority:
            record_event("case_priority_changed", "case", case.public_id, details={"priority": case.priority})
        db.session.commit()
        flash("Case details updated.", "success")
    return redirect(url_for("staff.case_detail", public_id=case.public_id))


@bp.post("/cases/<public_id>/reply")
@roles_required("staff")
def reply(public_id):
    case = visible_case(public_id, current_user)
    form = StaffMessageForm()
    if form.validate_on_submit():
        visibility = form.visibility.data
        db.session.add(Message(case=case, author=current_user, body=form.body.data.strip(), visibility=visibility))
        record_event("staff_message_added", "case", case.public_id, details={"visibility": visibility})
        case.updated_at = datetime.now(timezone.utc)
        db.session.commit()
        flash("Your note has been saved.", "success")
    return redirect(url_for("staff.case_detail", public_id=case.public_id))


@bp.post("/cases/<public_id>/request-information")
@roles_required("staff")
def request_information(public_id):
    case = visible_case(public_id, current_user)
    form = MessageForm()
    if form.validate_on_submit():
        old_status = case.status
        case.status = "awaiting_student"
        case.updated_at = datetime.now(timezone.utc)
        db.session.add(Message(case=case, author=current_user, body=form.body.data.strip(), visibility="public"))
        record_event("information_requested", "case", case.public_id, details={"from": old_status, "to": case.status, "visibility": "public"})
        db.session.commit()
        flash("The student has been asked for more information.", "success")
    return redirect(url_for("staff.case_detail", public_id=case.public_id))


@bp.get("/attachments/<int:attachment_id>")
@roles_required("staff")
def download_attachment(attachment_id):
    attachment = Attachment.query.get_or_404(attachment_id)
    if attachment.case.assigned_staff_id != current_user.id:
        abort(404)
    try:
        path = private_file_path(attachment.stored_name)
    except FileNotFoundError:
        abort(404)
    record_event("attachment_downloaded", "attachment", attachment.id)
    db.session.commit()
    return send_file(path, as_attachment=True, download_name=attachment.original_name, mimetype="application/octet-stream")
