from typing import Optional

from extensions import db
from models.user import User


def get_by_id(user_id: int) -> Optional[User]:
    return db.session.get(User, user_id)


def get_by_username(username: str) -> Optional[User]:
    return User.query.filter_by(username=username).first()


def get_by_email(email: str) -> Optional[User]:
    return User.query.filter_by(email=email).first()


def create(username: str, email: str, password_hash: str, tier: str) -> User:
    user = User(username=username, email=email, password_hash=password_hash, tier=tier)
    db.session.add(user)
    db.session.commit()
    return user
