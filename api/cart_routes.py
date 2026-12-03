from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from api.auth_routes import current_user
from services import cart_service
from utils.decorators import login_required

cart_bp = Blueprint("cart", __name__, url_prefix="/cart")


@cart_bp.route("/")
@login_required
def view_cart():
    user = current_user()
    contents = cart_service.get_cart_contents(session, user)
    total = cart_service.get_cart_total(session, user)
    return render_template("cart.html", contents=contents, total=total, user=user)


@cart_bp.route("/add", methods=["POST"])
@login_required
def add_to_cart():
    product_id = int(request.form["product_id"])
    quantity = int(request.form.get("quantity", 1))

    try:
        cart_service.add_to_cart(session, product_id, quantity)
        flash("Added to cart.", "success")
    except cart_service.CartError as exc:
        flash(str(exc), "danger")

    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/remove", methods=["POST"])
@login_required
def remove_from_cart():
    product_id = int(request.form["product_id"])
    cart_service.remove_from_cart(session, product_id)
    flash("Removed from cart.", "info")
    return redirect(url_for("cart.view_cart"))
