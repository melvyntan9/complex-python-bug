import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'shop.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Premium members get this extra fraction off the already-discounted price.
    PREMIUM_EXTRA_DISCOUNT = 0.10
