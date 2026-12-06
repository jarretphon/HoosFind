"""HoosFind application factory."""

from pathlib import Path
import secrets
import os

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, send_from_directory, url_for
from werkzeug.exceptions import HTTPException

from .config import environment_config
from . import db, security


def create_app(test_config=None):
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(environment_config())
    if test_config:
        app.config.update(test_config)
    mode = app.config["DATABASE_MODE"]
    if mode not in {"demo", "mysql"}:
        raise RuntimeError("DATABASE_MODE must be demo or mysql.")
    instance = Path(app.instance_path)
    instance.mkdir(parents=True, exist_ok=True)
    app.config.setdefault("DEMO_DATABASE", str(instance / "hoosfind-demo.sqlite"))
    app.config.setdefault("UPLOAD_FOLDER", str(instance / "uploads" / mode))
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    if not app.config.get("SECRET_KEY"):
        if mode == "mysql":
            raise RuntimeError("Set SECRET_KEY before starting in MySQL mode.")
        # Persist a private local secret so demo sessions survive restarts.
        secret_path = instance / ".demo-secret"
        try:
            with open(secret_path, "x", opener=lambda path, flags: os.open(path, flags, 0o600)) as file:
                file.write(secrets.token_hex(32))
        except FileExistsError:
            pass
        app.config["SECRET_KEY"] = secret_path.read_text()

    db.init_app(app)
    security.init_app(app)
    from .auth import bp as auth_bp
    from .items import bp as items_bp
    from .claims import bp as claims_bp
    from .dashboard import bp as dashboard_bp
    for blueprint in (auth_bp, items_bp, claims_bp, dashboard_bp):
        app.register_blueprint(blueprint)

    @app.get("/")
    def index():
        return redirect(url_for("items.index"))

    @app.get("/uploads/<filename>")
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.context_processor
    def template_config():
        return {"demo_mode": mode == "demo"}

    @app.errorhandler(HTTPException)
    def http_error(error):
        return render_template("error.html", code=error.code, message=error.description), error.code

    def database_error(error):
        # Avoid rendering the shared layout here: even the session lookup may have failed.
        app.logger.error("Database operation failed (%s)", type(error).__name__)
        return render_template("unavailable.html"), 503

    app.register_error_handler(db.DatabaseUnavailable, database_error)
    for error in db.ERRORS:
        app.register_error_handler(error, database_error)
    return app
