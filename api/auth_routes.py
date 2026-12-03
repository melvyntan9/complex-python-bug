from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models.user import TIER_REGULAR
from services import auth_service
from repositories import user_repository

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip()
        password = request.form["password"]
        tier = request.form.get("tier", TIER_REGULAR)

        try:
            user = auth_service.register_user(username, email, password, tier)
        except auth_service.AuthError as exc:
            flash(str(exc), "danger")
            return render_template("register.html")

        session["user_id"] = user.id
        flash(f"Welcome, {user.username}!", "success")
        return redirect(url_for("product.list_products"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        user = auth_service.authenticate_user(username, password)
        if user is None:
            flash("Invalid username or password.", "danger")
            return render_template("login.html")

        session["user_id"] = user.id
        flash(f"Welcome back, {user.username}!", "success")
        return redirect(url_for("product.list_products"))

    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return user_repository.get_by_id(user_id)
