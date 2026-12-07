from flask import abort

from app.models import Case


def visible_case(public_id, user):
    query = Case.query.filter_by(public_id=public_id)
    if user.role == "student":
        query = query.filter_by(student_id=user.id)
    elif user.role == "staff":
        query = query.filter_by(assigned_staff_id=user.id)
    elif user.role != "admin":
        abort(403)
    case = query.first()
    if case is None:
        abort(404)
    return case
