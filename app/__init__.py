from flask import Flask, jsonify
from sqlalchemy import text

from config import Config
from app.extensions import csrf, db, login_manager, migrate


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
    login_manager.login_view = "auth.login"  # this page is built in Milestone 3

    from app import models  # noqa: F401  (registers the tables)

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

    return app