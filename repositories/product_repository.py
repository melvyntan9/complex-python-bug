from typing import List, Optional

from extensions import db
from models.product import Product


def get_all(category: Optional[str] = None) -> List[Product]:
    query = Product.query
    if category:
        query = query.filter_by(category=category)
    return query.order_by(Product.id).all()


def get_by_id(product_id: int) -> Optional[Product]:
    return db.session.get(Product, product_id)


def decrement_stock(product_id: int, quantity: int) -> None:
    product = get_by_id(product_id)
    if product is None:
        raise ValueError(f"Product {product_id} does not exist")
    if product.stock < quantity:
        raise ValueError(f"Not enough stock for product {product_id}")
    product.stock -= quantity
    db.session.commit()
