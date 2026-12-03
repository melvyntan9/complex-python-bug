from datetime import datetime, timezone

from extensions import db

TIER_REGULAR = "regular"
TIER_PREMIUM = "premium"


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    tier = db.Column(db.String(20), nullable=False, default=TIER_REGULAR)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    orders = db.relationship("Order", backref="user", lazy=True)

    @property
    def is_premium(self) -> bool:
        return self.tier == TIER_PREMIUM

    def __repr__(self) -> str:
        return f"<User {self.username} ({self.tier})>"
