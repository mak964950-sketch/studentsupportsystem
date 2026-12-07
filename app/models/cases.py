import uuid
from datetime import datetime, timezone

from app.extensions import db
from app.models.types import EncryptedText


def utcnow():
    return datetime.now(timezone.utc)


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)
    slug = db.Column(db.String(90), nullable=False, unique=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    cases = db.relationship("Case", back_populates="category")


class Case(db.Model):
    __tablename__ = "cases"
    __table_args__ = (
        db.CheckConstraint("status IN ('new','in_progress','awaiting_student','closed')", name="ck_case_status"),
        db.CheckConstraint("priority IN ('low','normal','high','urgent')", name="ck_case_priority"),
        db.Index("ix_cases_student_updated", "student_id", "updated_at"),
        db.Index("ix_cases_staff_status", "assigned_staff_id", "status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(20), nullable=False, unique=True, index=True, default=lambda: uuid.uuid4().hex[:12].upper())
    title = db.Column(db.String(160), nullable=False, index=True)
    description = db.Column(EncryptedText, nullable=False)
    status = db.Column(db.String(24), nullable=False, default="new", index=True)
    priority = db.Column(db.String(12), nullable=False, default="normal", index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow, index=True)
    closed_at = db.Column(db.DateTime(timezone=True))

    student = db.relationship("User", back_populates="cases", foreign_keys=[student_id])
    assigned_staff = db.relationship("User", back_populates="assigned_cases", foreign_keys=[assigned_staff_id])
    category = db.relationship("Category", back_populates="cases")
    messages = db.relationship("Message", back_populates="case", cascade="all, delete-orphan", order_by="Message.created_at")
    attachments = db.relationship("Attachment", back_populates="case", cascade="all, delete-orphan", order_by="Attachment.created_at")


class Message(db.Model):
    __tablename__ = "messages"
    __table_args__ = (
        db.CheckConstraint("visibility IN ('public','internal')", name="ck_message_visibility"),
        db.Index("ix_messages_case_visibility", "case_id", "visibility"),
    )

    id = db.Column(db.Integer, primary_key=True)
    case_id = db.Column(db.Integer, db.ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    body = db.Column(EncryptedText, nullable=False)
    visibility = db.Column(db.String(12), nullable=False, default="public", index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    case = db.relationship("Case", back_populates="messages")
    author = db.relationship("User", back_populates="messages")


class Attachment(db.Model):
    __tablename__ = "attachments"

    id = db.Column(db.Integer, primary_key=True)
    case_id = db.Column(db.Integer, db.ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    uploader_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    stored_name = db.Column(db.String(80), nullable=False, unique=True)
    original_name = db.Column(db.String(255), nullable=False)
    content_type = db.Column(db.String(100), nullable=False)
    size_bytes = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    case = db.relationship("Case", back_populates="attachments")
    uploader = db.relationship("User")
