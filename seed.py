"""Populate the database with sample products and demo users.

Run with: python seed.py
"""
from app import create_app
from extensions import db
from models.product import Product
from models.user import TIER_PREMIUM, TIER_REGULAR
from services import auth_service

SAMPLE_PRODUCTS = [
    dict(name="Wireless Mouse", description="Ergonomic wireless mouse", category="electronics",
         price=29.99, discount_percent=10, stock=50),
    dict(name="Mechanical Keyboard", description="RGB mechanical keyboard", category="electronics",
         price=89.99, discount_percent=15, stock=30),
    dict(name="USB-C Hub", description="7-in-1 USB-C hub", category="electronics",
         price=39.99, discount_percent=0, stock=100),
    dict(name="Coffee Mug", description="Ceramic coffee mug", category="home",
         price=12.50, discount_percent=5, stock=200),
    dict(name="Desk Lamp", description="LED desk lamp", category="home",
         price=24.99, discount_percent=20, stock=40),
    dict(name="Notebook", description="A5 dotted notebook", category="office",
         price=6.99, discount_percent=0, stock=300),
]


def seed():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()

        for data in SAMPLE_PRODUCTS:
            db.session.add(Product(**data))
        db.session.commit()

        auth_service.register_user("alice", "alice@example.com", "password123", TIER_REGULAR)
        auth_service.register_user("priya", "priya@example.com", "password123", TIER_PREMIUM)

        print("Seeded database with sample products and demo users:")
        print("  regular user -> username=alice   password=password123")
        print("  premium user -> username=priya   password=password123")


if __name__ == "__main__":
    seed()
