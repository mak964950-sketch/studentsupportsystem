from flask import has_request_context
from flask_login import current_user

from app.extensions import db
from app.models import AuditEvent


def record_event(action, entity_type, entity_id, *, event_type="activity", details=None, actor=None):
    """Queue a minimal audit record in the separate audit database bind."""
    if actor is None and has_request_context() and current_user.is_authenticated:
        actor = current_user
    details = details or {}
    # Avoid request data, free-form messages, credentials, document names, and network addresses.
    safe_details = {key: value for key, value in details.items() if key in {
        "from", "to", "status", "priority", "category", "visibility", "field", "result", "count"
    }}
    db.session.add(AuditEvent(
        event_type=event_type,
        action=action,
        actor_id=getattr(actor, "id", None),
        actor_role=getattr(actor, "role", None),
        actor_label=getattr(actor, "name", None),
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=safe_details,
    ))


def record_login_attempt(email, success, user=None):
    # Do not put the email or password into audit records.
    record_event(
        "login_succeeded" if success else "login_failed",
        "authentication",
        getattr(user, "id", "anonymous"),
        event_type="security",
        details={"result": "success" if success else "failure"},
        actor=user,
    )
