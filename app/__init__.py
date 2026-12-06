import os

from flask import Flask, render_template
from flask_login import current_user

from .assessment.questions import DOMAINS
from .config import PLACEHOLDER_KEY, Config
from .extensions import csrf, db, login_manager
from .models import ASSESSMENT_STATUSES


def create_app(config_object=None):
    app = Flask(__name__)
    app.config.from_object(config_object or Config)
    os.makedirs(app.instance_path, exist_ok=True)

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(app.instance_path, "app.db")

    if not (app.debug or app.testing) and app.config["SECRET_KEY"] in (None, "", PLACEHOLDER_KEY):
        raise RuntimeError("Set a strong SECRET_KEY environment variable (see .env.example).")

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to continue."
    login_manager.login_message_category = "info"

    from .blueprints import auth, lecturer, main, student, support

    for module in (main, auth, student, lecturer, support):
        app.register_blueprint(module.bp)

    from .cli import register_cli

    register_cli(app)

    # --- template helpers ---
    app.jinja_env.globals.update(DOMAINS=DOMAINS, STATUSES=ASSESSMENT_STATUSES)

    @app.template_filter("band_label")
    def band_label(band):
        return {"low": "Low", "moderate": "Moderate", "elevated": "Elevated", "high": "High"}.get(band, band)

    @app.template_filter("date")
    def date_filter(value):
        return value.strftime("%d %b %Y") if value else ""

    @app.template_filter("datetime")
    def datetime_filter(value):
        return value.strftime("%d %b %Y, %H:%M") if value else ""

    # --- security headers ---
    @app.after_request
    def set_security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; img-src 'self' data:; script-src 'self'; "
            "frame-ancestors 'none'; form-action 'self'; base-uri 'self'"
        )
        if current_user.is_authenticated:
            resp.headers["Cache-Control"] = "no-store"  # don't cache personal results
        return resp

    # --- error pages ---
    messages = {
        403: ("Not allowed", "Your account doesn't have access to this page."),
        404: ("Page not found", "We couldn't find that page. It may have moved, or it may not be yours to view."),
        500: ("Something went wrong", "That was our fault. Please try again in a moment."),
    }

    def make_handler(code):
        def handler(_error):
            title, text = messages[code]
            return render_template("errors/error.html", code=code, title=title, text=text), code
        return handler

    for code in messages:
        app.register_error_handler(code, make_handler(code))

    with app.app_context():
        db.create_all()

    return app
