from pathlib import Path
from secrets import token_hex

from flask import Flask, redirect, render_template, send_from_directory, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect

from .config import Config
from .db import close_db


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    app.config["UPLOAD_FOLDER"] = str(Path(app.instance_path) / "uploads")
    if test_config is not None:
        app.config.update(test_config)

    instance = Path(app.instance_path)
    instance.mkdir(parents=True, exist_ok=True)
    if not app.secret_key:
        key_file = instance / "secret-key"
        try:
            with key_file.open("x", encoding="ascii") as file:
                key_file.chmod(0o600)
                file.write(token_hex(32))
        except FileExistsError:
            pass
        app.secret_key = key_file.read_text(encoding="ascii").strip()
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    CSRFProtect(app)
    app.teardown_appcontext(close_db)

    from .auth import bp as auth_bp
    from .claims import bp as claims_bp
    from .dashboard import bp as dashboard_bp
    from .items import bp as items_bp

    for blueprint in (auth_bp, items_bp, claims_bp, dashboard_bp):
        app.register_blueprint(blueprint)

    @app.get("/")
    def index():
        return redirect(url_for("items.browse"))

    @app.get("/uploads/<filename>")
    def uploaded_photo(filename):
        response = send_from_directory(app.config["UPLOAD_FOLDER"], filename)
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(CSRFError)
    def invalid_form(_error):
        return render_template("error.html", message="This form expired. Open the page and try again."), 400

    @app.errorhandler(413)
    def upload_too_large(_error):
        return render_template("error.html", message="The upload is too large. Use up to four photos, each under 5 MB."), 413

    return app
