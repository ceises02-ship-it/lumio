"""Shared columns for every record that will sync between devices."""
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import declared_attr

from ..extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class SyncMixin:
    # A UUID can be created on the device while offline without clashing.
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    version = db.Column(db.Integer, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False,
                           default=utcnow, onupdate=utcnow)
    deleted_at = db.Column(db.DateTime(timezone=True))

    # SQLAlchemy raises the version on each update and rejects stale writes.
    @declared_attr.directive
    def __mapper_args__(cls):
        return {"version_id_col": cls.version}

    def soft_delete(self):
        # Keep the row so other devices can learn that it was deleted.
        self.deleted_at = utcnow()
