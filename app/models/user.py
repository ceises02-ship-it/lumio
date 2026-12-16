import uuid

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

    def set_password(self, password):
        self.password_hash = hasher.hash(password)  # the password itself is never stored

    def check_password(self, password):
        try:
            return hasher.verify(self.password_hash, password)
        except VerifyMismatchError:
            return False
