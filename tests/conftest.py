import pytest

from app import create_app
from app.extensions import db
from app.services import login_guard
from config import TestConfig


@pytest.fixture(autouse=True)
def reset_login_guard():
    """Failed-login counters live in memory, so clear them around every test."""
    login_guard.clear_all()
    yield
    login_guard.clear_all()


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()