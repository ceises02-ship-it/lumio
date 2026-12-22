import hashlib
import uuid
from datetime import datetime, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from flask_login import UserMixin

from ..extensions import db
from .base import utcnow

hasher = PasswordHasher()


class User(UserMixin, db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = db.Column(db.String(254), unique=True, nullable=False)
    display_name = db.Column(db.String(80), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    email_verified_at = db.Column(db.DateTime(timezone=True))

    @property
    def is_verified(self):
        if self.email_verified_at:
            return True
        # Accounts made before verification existed are treated as verified.
        made = self.created_at if self.created_at.tzinfo else self.created_at.replace(tzinfo=timezone.utc)
        return made < datetime(2026, 12, 20, tzinfo=timezone.utc)

    def fingerprint(self):
        # Changes whenever the password changes, which ends sessions and reset links made before.
        return hashlib.sha256(self.password_hash.encode()).hexdigest()[:16]

    def get_id(self):
        return f"{self.id}:{self.fingerprint()}"

    def set_password(self, password):
        self.password_hash = hasher.hash(password)  # the password itself is never stored

    def check_password(self, password):
        try:
            return hasher.verify(self.password_hash, password)
        except VerifyMismatchError:
            return False
