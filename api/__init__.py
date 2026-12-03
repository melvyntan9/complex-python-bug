from api.auth_routes import auth_bp
from api.cart_routes import cart_bp
from api.order_routes import order_bp
from api.product_routes import product_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(order_bp)
