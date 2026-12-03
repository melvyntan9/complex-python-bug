from flask import Blueprint, abort, render_template, request

from api.auth_routes import current_user
from repositories import product_repository
from services import pricing_service

product_bp = Blueprint("product", __name__, url_prefix="/products")


@product_bp.route("/")
def list_products():
    category = request.args.get("category")
    products = product_repository.get_all(category=category)
    user = current_user()
    tier = user.tier if user else "regular"

    items = [
        {"product": p, "unit_price": pricing_service.price_for_user(p.id, tier)}
        for p in products
    ]
    return render_template("products.html", items=items, user=user, category=category)


@product_bp.route("/<int:product_id>")
def product_detail(product_id):
    product = product_repository.get_by_id(product_id)
    if product is None:
        abort(404)
    user = current_user()
    tier = user.tier if user else "regular"
    unit_price = pricing_service.price_for_user(product_id, tier)
    return render_template("product_detail.html", product=product, unit_price=unit_price, user=user)
