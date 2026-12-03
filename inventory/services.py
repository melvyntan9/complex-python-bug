from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Activity, Order, Product


def _quantity(value):
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 1_000_000:
        raise ValidationError("Enter a whole number of units between 1 and 1,000,000.")


def _record(product, action, description, order=None):
    Activity.objects.create(product=product, order=order, action=action, description=description)


@transaction.atomic
def create_order(*, customer, product_id, quantity):
    _quantity(quantity)
    customer = customer.strip()
    if not customer or len(customer) > 100:
        raise ValidationError("Enter a customer name of up to 100 characters.")
    product = Product.objects.select_for_update().get(pk=product_id)
    order = Order.objects.create(
        customer=customer, product=product, quantity=quantity, unit_price=product.price,
    )
    _record(product, "Order created", f"{order.reference}: {quantity} units for {customer}.", order)
    return order


def _locked_order(order_id):
    order = Order.objects.select_for_update().get(pk=order_id)
    product = Product.objects.select_for_update().get(pk=order.product_id)
    return order, product


@transaction.atomic
def reserve_order(order_id):
    order, product = _locked_order(order_id)
    if order.status != Order.Status.DRAFT:
        raise ValidationError("Only draft orders can be reserved.")
    if order.quantity > product.available:
        raise ValidationError(f"Only {product.available} units are available. Receive stock or reduce your next order.")
    product.reserved += order.quantity
    product.save(update_fields=["reserved"])
    order.status = Order.Status.RESERVED
    order.save(update_fields=["status", "updated_at"])
    _record(product, "Stock reserved", f"{order.reference}: reserved {order.quantity} units.", order)


@transaction.atomic
def ship_order(order_id, quantity):
    _quantity(quantity)
    order, product = _locked_order(order_id)
    if not order.can_ship:
        raise ValidationError("Reserve this order before shipping. Closed orders cannot be shipped.")
    if quantity > order.remaining:
        raise ValidationError(f"This order has only {order.remaining} units left to ship.")
    if quantity > product.on_hand or quantity > product.reserved:
        raise ValidationError("There is not enough reserved stock to ship these units.")
    product.on_hand -= quantity
    product.reserved -= quantity
    product.save(update_fields=["on_hand", "reserved"])
    order.shipped += quantity
    order.status = Order.Status.SHIPPED if order.remaining == 0 else Order.Status.PARTIAL
    order.save(update_fields=["shipped", "status", "updated_at"])
    _record(product, "Shipment dispatched", f"{order.reference}: shipped {quantity} units; {order.remaining} remaining.", order)


@transaction.atomic
def cancel_order(order_id):
    order, product = _locked_order(order_id)
    if not order.can_cancel:
        raise ValidationError("This order is already closed.")
    if order.can_ship:
        product.reserved = max(0, product.reserved - order.quantity)
        product.save(update_fields=["reserved"])
    order.status = Order.Status.CANCELLED
    order.save(update_fields=["status", "updated_at"])
    _record(product, "Order cancelled", f"{order.reference}: cancelled {order.remaining} unshipped units.", order)


@transaction.atomic
def receive_stock(product_id, quantity, note=""):
    _quantity(quantity)
    note = note.strip()
    if len(note) > 120:
        raise ValidationError("Delivery references must be 120 characters or fewer.")
    product = Product.objects.select_for_update().get(pk=product_id)
    if product.on_hand + quantity > 2_147_483_647:
        raise ValidationError("This receipt would exceed the supported inventory capacity.")
    product.on_hand += quantity
    product.save(update_fields=["on_hand"])
    description = f"Received {quantity} units of {product.sku}."
    if note:
        description += f" Reference: {note}"
    _record(product, "Stock received", description)
