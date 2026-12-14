from flask import Flask, jsonify, render_template
from flask_wtf.csrf import CSRFError
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config
from app.extensions import csrf, db, login_manager, migrate
from app.utils import format_inr, format_kwh

CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' https://cdn.jsdelivr.net",
    "style-src 'self' https://cdn.jsdelivr.net",
    "font-src 'self' https://cdn.jsdelivr.net",
    "img-src 'self' data:",
    "connect-src 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "object-src 'none'",
])


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY is not set. Check your .env file.")
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL is not set. Check your .env file.")

    if app.config.get("BEHIND_PROXY"):
        # On Render the app sits behind a proxy that terminates HTTPS
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to view that page."
    login_manager.login_message_category = "warning"

    app.jinja_env.filters["inr"] = format_inr
    app.jinja_env.filters["kwh"] = format_kwh

    from app import models  # noqa: F401  (registers the tables)
    from app.routes import analytics, auth, buildings, dashboard, energy, recommendations

    app.register_blueprint(auth.bp)
    app.register_blueprint(dashboard.bp)
    app.register_blueprint(buildings.bp)
    app.register_blueprint(energy.bp)
    app.register_blueprint(analytics.bp)
    app.register_blueprint(recommendations.bp)

    @app.route("/health")
    def health():
        return jsonify(status="ok", app="GreenCampus Cloud")

    @app.route("/health/db")
    def health_db():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify(database="connected")
        except Exception:
            return jsonify(database="unavailable"), 503

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("Content-Security-Policy", CSP)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if app.config.get("SESSION_COOKIE_SECURE"):
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        if response.mimetype == "text/html":
            response.headers["Cache-Control"] = "no-store"  # private pages are not kept in the cache
        return response

    @app.errorhandler(CSRFError)
    def csrf_error(e):
        return render_template(
            "error.html", code=400,
            message="Your form expired or could not be verified. Please go back, refresh the page and try again.",
        ), 400

    @app.errorhandler(OperationalError)
    def database_unavailable(e):
        db.session.rollback()
        app.logger.error("Database unavailable (%s)", e.__class__.__name__)
        # minimal=True: this page must not touch the database again
        return render_template(
            "error.html", code=503, minimal=True,
            message="The database is temporarily unavailable. Please try again in a moment.",
        ), 503

    @app.errorhandler(403)
    def forbidden(e):
        return render_template(
            "error.html", code=403, message="You do not have permission to view this page."
        ), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        return render_template(
            "error.html", code=500, message="Something went wrong on our side."
        ), 500

    return app