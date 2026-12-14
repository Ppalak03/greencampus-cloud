import os
import subprocess
import sys
from pathlib import Path

from flask import request

from app import create_app
from config import TestConfig

ROOT = Path(__file__).resolve().parent.parent


def test_dockerfile_is_production_ready():
    text = (ROOT / "Dockerfile").read_text()
    assert "gunicorn" in text
    assert "${PORT" in text          # uses the port assigned by the platform
    assert "USER appuser" in text    # does not run as root
    assert "--workers 1" in text     # the login-lockout counter is kept in memory


def test_dockerignore_keeps_secrets_out_of_the_image():
    lines = [line.strip() for line in (ROOT / ".dockerignore").read_text().splitlines()]
    assert ".env" in lines


def test_requirements_include_production_packages():
    text = (ROOT / "requirements.txt").read_text().lower()
    for package in ("gunicorn", "psycopg", "flask-sqlalchemy", "flask-login",
                    "flask-wtf", "flask-migrate", "email-validator"):
        assert package in text, package


def test_ci_workflow_runs_tests_on_push_and_pull_request():
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    assert "push" in text
    assert "pull_request" in text
    assert "pytest" in text


def test_render_blueprint_keeps_database_url_out_of_the_file():
    text = (ROOT / "render.yaml").read_text()
    assert "healthCheckPath: /health" in text
    assert "FLASK_ENV" in text and "production" in text
    assert "DATABASE_URL" in text and "sync: false" in text


def _config_flags(flask_env):
    code = "import config; print(config.Config.SESSION_COOKIE_SECURE, config.Config.BEHIND_PROXY)"
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True,
        env={**os.environ, "FLASK_ENV": flask_env},
    )
    return result.stdout.strip()


def test_production_flag_enables_secure_cookies_and_proxy_support():
    assert _config_flags("production") == "True True"
    assert _config_flags("development") == "False False"


class BehindProxy(TestConfig):
    BEHIND_PROXY = True


def _app_with_scheme_route(config_class):
    app = create_app(config_class)

    @app.route("/scheme")
    def scheme():
        return request.scheme

    return app.test_client()


def test_proxy_headers_are_trusted_only_when_behind_a_proxy():
    headers = {"X-Forwarded-Proto": "https"}
    behind = _app_with_scheme_route(BehindProxy)
    assert behind.get("/scheme", headers=headers).get_data(as_text=True) == "https"
    direct = _app_with_scheme_route(TestConfig)
    assert direct.get("/scheme", headers=headers).get_data(as_text=True) == "http"