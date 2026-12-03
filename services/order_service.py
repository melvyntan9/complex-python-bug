from models.user import User
from repositories import order_repository, product_repository
from services import cart_service, pricing_service


class OrderError(Exception):
    pass


def place_order(session, user: User):
    cart_contents = cart_service.get_cart_contents(session, user)
    if not cart_contents:
        raise OrderError("Your cart is empty.")

    for line in cart_contents:
        if line["product"].stock < line["quantity"]:
            raise OrderError(f"Not enough stock for {line['product'].name}.")

    total_price = sum(line["subtotal"] for line in cart_contents)
    order = order_repository.create_order(user.id, round(total_price, 2))

    for line in cart_contents:
        order_repository.add_order_item(
            order_id=order.id,
            product_id=line["product"].id,
            quantity=line["quantity"],
            price_at_purchase=pricing_service.price_for_user(line["product"].id, user.tier),
        )
        product_repository.decrement_stock(line["product"].id, line["quantity"])

    cart_service.clear_cart(session)
    return order


def list_orders_for_user(user: User):
    return order_repository.get_orders_for_user(user.id)
