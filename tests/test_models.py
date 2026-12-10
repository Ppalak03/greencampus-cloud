from datetime import date
import pytest
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from app.models import Building, EnergyRecord, User
from config import TestConfig


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def test_password_is_hashed(app):
    user = User(name="A", email="a@example.com")
    user.set_password("Secret123")
    assert user.password_hash != "Secret123"
    assert user.check_password("Secret123")
    assert not user.check_password("wrong")


def test_duplicate_email_rejected(app):
    for _ in range(2):
        u = User(name="A", email="a@example.com")
        u.set_password("x")
        db.session.add(u)
    with pytest.raises(IntegrityError):
        db.session.commit()


def test_one_reading_per_building_per_day(app):
    b = Building(name="Library", building_type="Library")
    db.session.add(b)
    db.session.flush()
    for _ in range(2):
        db.session.add(EnergyRecord(
            building_id=b.id, consumption_kwh=10, reading_date=date(2026, 1, 1),
            electricity_rate=8, estimated_cost=80,
        ))
    with pytest.raises(IntegrityError):
        db.session.commit()