from datetime import datetime, timezone
from pathlib import Path

from flask import abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user
from sqlalchemy import func, or_
from werkzeug.utils import secure_filename

from app.admin import bp
from app.extensions import db
from app.forms import AssignmentForm, CaseUpdateForm, CategoryForm, StaffCreateForm
from app.models import AuditEvent, Case, Category, Message, User
from app.security.decorators import roles_required
from app.services.audit import record_event
from app.services.cases import visible_case
from app.services.storage import private_file_path


@bp.get("/")
@roles_required("admin")
def dashboard():
    cases_total = Case.query.count()
    status_counts = {status: Case.query.filter_by(status=status).count() for status in ("new", "in_progress", "awaiting_student", "closed")}
    priority_counts = {priority: Case.query.filter_by(priority=priority).count() for priority in ("low", "normal", "high", "urgent")}
    categories = db.session.query(Category.name, func.count(Case.id)).outerjoin(Case).group_by(Category.id).order_by(Category.name).all()
    recent = AuditEvent.query.order_by(AuditEvent.created_at.desc()).limit(8).all()
    return render_template("admin/dashboard.html", cases_total=cases_total, status_counts=status_counts, priority_counts=priority_counts, categories=categories, recent=recent)


@bp.get("/cases")
@roles_required("admin")
def cases():
    query = Case.query.join(User, Case.student_id == User.id)
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")
    category_id = request.args.get("category", type=int)
    search = request.args.get("q", "").strip()[:100]
    if status in {"new", "in_progress", "awaiting_student", "closed"}:
        query = query.filter(Case.status == status)
    if priority in {"low", "normal", "high", "urgent"}:
        query = query.filter(Case.priority == priority)
    if category_id:
        query = query.filter(Case.category_id == category_id)
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(Case.title.ilike(pattern), Case.public_id.ilike(pattern), User.name.ilike(pattern), User.email.ilike(pattern)))
    pagination = query.order_by(Case.updated_at.desc()).paginate(page=request.args.get("page", 1, type=int), per_page=12, error_out=False)
    categories = Category.query.order_by(Category.name).all()
    return render_template("admin/cases.html", pagination=pagination, status=status, priority=priority, category_id=category_id, search=search, categories=categories)


@bp.get("/cases/<public_id>")
@roles_required("admin")
def case_detail(public_id):
    case = visible_case(public_id, current_user)
    messages = Message.query.filter_by(case_id=case.id).order_by(Message.created_at.asc()).all()
    update_form = CaseUpdateForm(status=case.status, priority=case.priority)
    assignment_form = AssignmentForm(staff_id=case.assigned_staff_id or 0)
    staff = User.query.filter_by(role="staff", is_active=True).order_by(User.name).all()
    assignment_form.staff_id.choices = [(0, "Unassigned")] + [(user.id, user.name) for user in staff]
    events = AuditEvent.query.filter_by(entity_type="case", entity_id=case.public_id).order_by(AuditEvent.created_at.desc()).limit(200).all()
    return render_template("admin/case_detail.html", case=case, messages=messages, update_form=update_form, assignment_form=assignment_form, staff=staff, events=events)


@bp.post("/cases/<public_id>/update")
@roles_required("admin")
def update_case(public_id):
    case = visible_case(public_id, current_user)
    form = CaseUpdateForm()
    if form.validate_on_submit():
        old_status, old_priority = case.status, case.priority
        case.status, case.priority = form.status.data, form.priority.data
        case.closed_at = datetime.now(timezone.utc) if case.status == "closed" else None
        if old_status != case.status:
            record_event("case_status_changed", "case", case.public_id, details={"from": old_status, "to": case.status})
        if old_priority != case.priority:
            record_event("case_priority_changed", "case", case.public_id, details={"priority": case.priority})
        db.session.commit()
        flash("Case details updated.", "success")
    return redirect(url_for("admin.case_detail", public_id=case.public_id))


@bp.post("/cases/<public_id>/assign")
@roles_required("admin")
def assign_case(public_id):
    case = visible_case(public_id, current_user)
    form = AssignmentForm()
    active_staff = User.query.filter_by(role="staff", is_active=True).order_by(User.name).all()
    form.staff_id.choices = [(0, "Unassigned")] + [(user.id, user.name) for user in active_staff]
    if form.validate_on_submit():
        new_id = form.staff_id.data or None
        assignee = User.query.filter_by(id=new_id, role="staff", is_active=True).first() if new_id else None
        if new_id and assignee is None:
            abort(400)
        old_id = case.assigned_staff_id
        case.assigned_staff = assignee
        if old_id != new_id:
            record_event("case_assignment_changed", "case", case.public_id, details={"from": old_id or "unassigned", "to": new_id or "unassigned"})
            db.session.commit()
            flash("Case assignment updated.", "success")
    return redirect(url_for("admin.case_detail", public_id=case.public_id))


@bp.get("/users")
@roles_required("admin")
def users():
    role = request.args.get("role", "")
    search = request.args.get("q", "").strip()[:100]
    query = User.query
    if role in {"student", "staff", "admin"}:
        query = query.filter_by(role=role)
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(User.name.ilike(pattern), User.email.ilike(pattern)))
    pagination = query.order_by(User.created_at.desc()).paginate(page=request.args.get("page", 1, type=int), per_page=15, error_out=False)
    return render_template("admin/users.html", pagination=pagination, role=role, search=search)


@bp.route("/users/new-staff", methods=["GET", "POST"])
@roles_required("admin")
def new_staff():
    form = StaffCreateForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter(func.lower(User.email) == email).first():
            flash("An account already uses that email address.", "danger")
        else:
            user = User(name=form.name.data.strip(), email=email, role="staff", is_active=True)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.flush()
            record_event("staff_account_created", "user", user.id, event_type="audit")
            db.session.commit()
            flash("Support staff account created.", "success")
            return redirect(url_for("admin.users"))
    return render_template("admin/new_staff.html", form=form)


@bp.post("/users/<int:user_id>/toggle-active")
@roles_required("admin")
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot deactivate your own administrator account.", "warning")
    elif user.role == "admin" and user.is_active and User.query.filter_by(role="admin", is_active=True).count() <= 1:
        flash("At least one active administrator account must remain.", "warning")
    else:
        user.is_active = not user.is_active
        if user.role == "staff" and not user.is_active:
            for case in Case.query.filter_by(assigned_staff_id=user.id).all():
                case.assigned_staff = None
                record_event("case_assignment_changed", "case", case.public_id, details={"from": user.id, "to": "unassigned"})
        record_event("user_access_changed", "user", user.id, event_type="security", details={"result": "active" if user.is_active else "inactive"})
        db.session.commit()
        flash("Account access updated.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/categories", methods=["GET", "POST"])
@roles_required("admin")
def categories():
    form = CategoryForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        slug = secure_filename(name.lower()).replace("_", "-")
        if not slug or Category.query.filter(or_(func.lower(Category.name) == name.lower(), Category.slug == slug)).first():
            flash("That category name already exists or is not valid.", "danger")
        else:
            category = Category(name=name, slug=slug)
            db.session.add(category)
            db.session.flush()
            record_event("category_created", "category", category.id)
            db.session.commit()
            flash("Category added.", "success")
            return redirect(url_for("admin.categories"))
    all_categories = Category.query.order_by(Category.name).all()
    return render_template("admin/categories.html", form=form, categories=all_categories)


@bp.post("/categories/<int:category_id>/toggle-active")
@roles_required("admin")
def toggle_category(category_id):
    category = Category.query.get_or_404(category_id)
    category.is_active = not category.is_active
    record_event("category_access_changed", "category", category.id, details={"result": "active" if category.is_active else "inactive"})
    db.session.commit()
    flash("Category availability updated.", "success")
    return redirect(url_for("admin.categories"))


@bp.get("/audit")
@roles_required("admin")
def audit_log():
    event_type = request.args.get("type", "")
    action = request.args.get("action", "").strip()[:80]
    query = AuditEvent.query
    if event_type in {"activity", "audit", "security"}:
        query = query.filter_by(event_type=event_type)
    if action:
        query = query.filter(AuditEvent.action.ilike(f"%{action}%"))
    pagination = query.order_by(AuditEvent.created_at.desc()).paginate(page=request.args.get("page", 1, type=int), per_page=25, error_out=False)
    return render_template("admin/audit.html", pagination=pagination, event_type=event_type, action=action)


@bp.get("/attachments/<int:attachment_id>")
@roles_required("admin")
def download_attachment(attachment_id):
    from app.models import Attachment

    attachment = Attachment.query.get_or_404(attachment_id)
    try:
        path = private_file_path(attachment.stored_name)
    except FileNotFoundError:
        abort(404)
    record_event("attachment_downloaded", "attachment", attachment.id)
    db.session.commit()
    return send_file(path, as_attachment=True, download_name=attachment.original_name, mimetype="application/octet-stream")
