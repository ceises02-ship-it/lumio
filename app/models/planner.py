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


class Event(SyncMixin, db.Model):
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False, index=True)
    subject_id = db.Column(db.String(36), db.ForeignKey("subject.id"))
    title = db.Column(db.String(120), nullable=False)
    type = db.Column(db.String(6), nullable=False)
    # The date and time as the student typed them (local time).
    day = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)


class StudySession(SyncMixin, db.Model):
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False, index=True)
    subject_id = db.Column(db.String(36), db.ForeignKey("subject.id"))
    started_at = db.Column(db.DateTime(timezone=True), nullable=False)
    ended_at = db.Column(db.DateTime(timezone=True), nullable=False)
    focused_seconds = db.Column(db.Integer, nullable=False)


class Note(SyncMixin, db.Model):
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False, index=True)
    subject_id = db.Column(db.String(36), db.ForeignKey("subject.id"))
    title = db.Column(db.String(120), nullable=False)
    body = db.Column(db.Text, nullable=False, default="")
    month = db.Column(db.String(7), nullable=False)  # YYYY-MM


class Goal(SyncMixin, db.Model):
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False, index=True)
    target_minutes = db.Column(db.Integer, nullable=False)


class Reminder(SyncMixin, db.Model):
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    remind_at = db.Column(db.DateTime, nullable=False)  # the student's local time
    dismissed_at = db.Column(db.DateTime(timezone=True))
