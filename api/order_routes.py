from flask import Blueprint, flash, redirect, render_template, session, url_for

from api.auth_routes import current_user
from services import order_service
from utils.decorators import login_required

order_bp = Blueprint("order", __name__, url_prefix="/orders")


@order_bp.route("/")
@login_required
def list_orders():
    user = current_user()
    orders = order_service.list_orders_for_user(user)
    return render_template("orders.html", orders=orders, user=user)


@order_bp.route("/checkout", methods=["POST"])
@login_required
def checkout():
    user = current_user()
    try:
        order = order_service.place_order(session, user)
        flash(f"Order #{order.id} placed successfully!", "success")
    except order_service.OrderError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("cart.view_cart"))

    return redirect(url_for("order.list_orders"))
