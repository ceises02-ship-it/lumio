from ..extensions import db
from .base import SyncMixin


class Subject(SyncMixin, db.Model):
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)


class Assignment(SyncMixin, db.Model):
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False, index=True)
    subject_id = db.Column(db.String(36), db.ForeignKey("subject.id"))
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    due_date = db.Column(db.Date, nullable=False)
    priority = db.Column(db.String(6), nullable=False, default="medium")
    completed_at = db.Column(db.DateTime(timezone=True))
