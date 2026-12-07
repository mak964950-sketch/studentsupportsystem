from datetime import datetime, timezone

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class AuditEvent(db.Model):
    __bind_key__ = "audit"
    __tablename__ = "audit_events"
    __table_args__ = (
        db.Index("ix_audit_entity", "entity_type", "entity_id", "created_at"),
        db.Index("ix_audit_actor", "actor_id", "created_at"),
        db.Index("ix_audit_type_time", "event_type", "created_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(20), nullable=False, default="activity")
    action = db.Column(db.String(80), nullable=False)
    actor_id = db.Column(db.Integer, index=True)
    actor_role = db.Column(db.String(16))
    actor_label = db.Column(db.String(120))
    entity_type = db.Column(db.String(40), nullable=False, index=True)
    entity_id = db.Column(db.String(40), nullable=False, index=True)
    details = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
