"""Application factory for the HoosFind scaffold."""

from flask import Flask, render_template

from .config import Config


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config is not None:
        app.config.update(test_config)

    from .auth import bp as auth_bp
    from .items import bp as items_bp
    from .claims import bp as claims_bp
    from .dashboard import bp as dashboard_bp

    for blueprint in (auth_bp, items_bp, claims_bp, dashboard_bp):
        app.register_blueprint(blueprint)

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
