from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models import Building, EnergyRecord
from app.services import stats
from app.services.calculations import calculate_cost
from app.utils import format_inr, format_kwh

TODAY = date(2026, 12, 15)


def add_record(building, day, kwh, rate=8):
    db.session.add(EnergyRecord(
        building_id=building.id, reading_date=day, consumption_kwh=kwh,
        electricity_rate=rate, estimated_cost=calculate_cost(kwh, rate),
    ))


@pytest.fixture
def sample(app):
    lab = Building(name="Lab", building_type="Laboratory")
    library = Building(name="Library", building_type="Library")
    db.session.add_all([lab, library])
    db.session.flush()
    add_record(lab, TODAY, 100)
    add_record(lab, TODAY - timedelta(days=1), 50)
    add_record(lab, date(2026, 11, 30), 20)
    add_record(library, TODAY, 30)
    db.session.commit()


def register_and_login(client):
    client.post("/register", data={
        "name": "Asha", "email": "a@example.com",
        "password": "Secret123", "confirm_password": "Secret123"})
    client.post("/login", data={"email": "a@example.com", "password": "Secret123"})


def test_summary_matches_database(sample):
    s = stats.get_summary(today=TODAY)
    assert float(s["total_kwh"]) == 200
    assert float(s["total_cost"]) == 1600
    assert s["record_count"] == 4
    assert s["building_count"] == 2
    assert float(s["month_kwh"]) == 180
    assert s["month_label"] == "December 2026"
    assert s["top_building"] == "Lab"
    assert s["top_building_kwh"] == 170


def test_building_totals_sorted(sample):
    assert stats.building_totals() == [("Lab", 170.0), ("Library", 30.0)]


def test_daily_series(sample):
    d = stats.daily_series(days=30, today=TODAY)
    assert len(d["labels"]) == len(d["values"]) == 30
    assert d["values"][-1] == 130
    assert d["values"][-2] == 50
    assert sum(d["values"]) == 200


def test_monthly_series(sample):
    m = stats.monthly_series(months=6, today=TODAY)
    assert len(m["values"]) == 6
    assert m["labels"][0] == "Jul 2026"
    assert m["labels"][-1] == "Dec 2026"
    assert m["values"][-1] == 180
    assert m["values"][-2] == 20


def test_dashboard_page_shows_real_values(client, sample):
    register_and_login(client)
    html = client.get("/dashboard").get_data(as_text=True)
    assert "200.00" in html
    assert "₹1,600.00" in html
    assert "Lab" in html
    assert "Library" in html


def test_dashboard_handles_empty_database(client):
    register_and_login(client)
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "No consumption records yet" in response.get_data(as_text=True)


def test_profile_requires_login(client):
    assert client.get("/profile").status_code == 302


def test_profile_page(client):
    register_and_login(client)
    html = client.get("/profile").get_data(as_text=True)
    assert "a@example.com" in html
    assert "Asha" in html


def test_money_and_kwh_formatting():
    assert format_inr(2000) == "₹2,000.00"
    assert format_inr(1234567.5) == "₹12,34,567.50"
    assert format_inr(None) == "₹0.00"
    assert format_kwh(1234.5) == "1,234.50"