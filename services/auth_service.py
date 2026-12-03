from typing import Optional

from models.user import TIER_PREMIUM, TIER_REGULAR, User
from repositories import user_repository
from utils.security import hash_password, verify_password

VALID_TIERS = (TIER_REGULAR, TIER_PREMIUM)


class AuthError(Exception):
    pass


def register_user(username: str, email: str, password: str, tier: str = TIER_REGULAR) -> User:
    if tier not in VALID_TIERS:
        raise AuthError(f"Unknown membership tier: {tier}")
    if user_repository.get_by_username(username) is not None:
        raise AuthError("That username is already taken.")
    if user_repository.get_by_email(email) is not None:
        raise AuthError("That email is already registered.")

    password_hash = hash_password(password)
    return user_repository.create(username, email, password_hash, tier)


def authenticate_user(username: str, password: str) -> Optional[User]:
    user = user_repository.get_by_username(username)
    if user is None:
        return None
    if not verify_password(user.password_hash, password):
        return None
    return user
