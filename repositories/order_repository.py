from typing import List

from extensions import db
from models.order import Order, OrderItem


def create_order(user_id: int, total_price: float) -> Order:
    order = Order(user_id=user_id, total_price=total_price)
    db.session.add(order)
    db.session.commit()
    return order


def add_order_item(order_id: int, product_id: int, quantity: int, price_at_purchase: float) -> OrderItem:
    item = OrderItem(
        order_id=order_id,
        product_id=product_id,
        quantity=quantity,
        price_at_purchase=price_at_purchase,
    )
    db.session.add(item)
    db.session.commit()
    return item


def get_orders_for_user(user_id: int) -> List[Order]:
    return Order.query.filter_by(user_id=user_id).order_by(Order.created_at.desc()).all()
