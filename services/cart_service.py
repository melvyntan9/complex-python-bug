from typing import Dict, List

from models.user import User
from repositories import product_repository
from services import pricing_service

CART_SESSION_KEY = "cart"


class CartError(Exception):
    pass


def _get_raw_cart(session) -> Dict[str, int]:
    return session.setdefault(CART_SESSION_KEY, {})


def add_to_cart(session, product_id: int, quantity: int = 1) -> None:
    product = product_repository.get_by_id(product_id)
    if product is None:
        raise CartError(f"Product {product_id} does not exist")
    if quantity < 1:
        raise CartError("Quantity must be at least 1")

    cart = _get_raw_cart(session)
    key = str(product_id)
    cart[key] = cart.get(key, 0) + quantity
    session[CART_SESSION_KEY] = cart
    session.modified = True


def remove_from_cart(session, product_id: int) -> None:
    cart = _get_raw_cart(session)
    cart.pop(str(product_id), None)
    session[CART_SESSION_KEY] = cart
    session.modified = True


def clear_cart(session) -> None:
    session[CART_SESSION_KEY] = {}
    session.modified = True


def get_cart_contents(session, user: User) -> List[dict]:
    cart = _get_raw_cart(session)
    contents = []
    for product_id_str, quantity in cart.items():
        product_id = int(product_id_str)
        product = product_repository.get_by_id(product_id)
        if product is None:
            continue
        unit_price = pricing_service.price_for_user(product_id, user.tier)
        contents.append(
            {
                "product": product,
                "quantity": quantity,
                "unit_price": unit_price,
                "subtotal": round(unit_price * quantity, 2),
            }
        )
    return contents


def get_cart_total(session, user: User) -> float:
    return round(sum(line["subtotal"] for line in get_cart_contents(session, user)), 2)
