from flask import Flask

from api import register_blueprints
from config import Config
from extensions import db


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)
    register_blueprints(app)

    with app.app_context():
        db.create_all()

    @app.route("/")
    def home():
        from flask import redirect, url_for

        return redirect(url_for("product.list_products"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
