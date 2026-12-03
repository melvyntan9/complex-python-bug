from flask import current_app

from models.user import TIER_PREMIUM
from repositories import product_repository
from utils.cache import cache_result


@cache_result
def calculate_discounted_price(product_id: int, tier: str) -> float:
    """Compute the final unit price for a product for a given membership tier.

    Regular members pay the product's own discounted price. Premium members
    get an additional percentage off on top of that, configured via
    PREMIUM_EXTRA_DISCOUNT.
    """
    product = product_repository.get_by_id(product_id)
    if product is None:
        raise ValueError(f"Product {product_id} does not exist")

    price = product.price * (1 - product.discount_percent / 100)

    if tier == TIER_PREMIUM:
        extra_discount = current_app.config["PREMIUM_EXTRA_DISCOUNT"]
        price = price * (1 - extra_discount)

    return round(price, 2)


def price_for_user(product_id: int, user_tier: str) -> float:
    return calculate_discounted_price(product_id, tier=user_tier)
