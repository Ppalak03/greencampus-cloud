from flask import Flask, jsonify, render_template
from sqlalchemy import text

from config import Config
from app.extensions import csrf, db, login_manager, migrate
from app.utils import format_inr, format_kwh


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY is not set. Check your .env file.")
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL is not set. Check your .env file.")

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