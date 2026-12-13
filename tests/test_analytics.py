import csv
import io
from datetime import date

import pytest

from app.extensions import db
from app.models import Building, EnergyRecord, User
from app.services import analytics
from app.services.calculations import calculate_cost

START = date(2026, 1, 1)
END = date(2026, 1, 31)


def make_user(email, role):
    user = User(name="Test " + role, email=email, role=role)
    user.set_password("Secret123")
    db.session.add(user)
    db.session.commit()


@pytest.fixture
def user_client(app, client):
    make_user("user@example.com", "user")
    client.post("/login", data={"email": "user@example.com", "password": "Secret123"})
    return client


def make_building(name):
    building = Building(name=name, building_type="Library")
    db.session.add(building)
    db.session.commit()
    return building.id


def add_record(building_id, day, kwh, rate=8, remarks=None):
    db.session.add(EnergyRecord(
        building_id=building_id, reading_date=day, consumption_kwh=kwh,
        electricity_rate=rate, estimated_cost=calculate_cost(kwh, rate), remarks=remarks,
    ))
    db.session.commit()


@pytest.fixture
def data(app):
    """A: Jan 1 = 100, Jan 2 = 50.  B: Jan 1 = 30.  C: no readings.  Plus out-of-range readings."""
    a, b, c = make_building("A"), make_building("B"), make_building("C")
    add_record(a, date(2026, 1, 1), 100)
    add_record(a, date(2026, 1, 2), 50)
    add_record(b, date(2026, 1, 1), 30)
    add_record(a, date(2025, 12, 20), 10)    # before the range
    add_record(b, date(2026, 2, 20), 500)    # after the range
    return {"a": a, "b": b, "c": c}


def test_analytics_requires_login(client):
    assert client.get("/analytics/").status_code == 302
    assert client.get("/analytics/export.csv").status_code == 302


def test_summary_values(data):
    s = analytics.summary(START, END)
    assert s["total_kwh"] == 180
    assert s["total_cost"] == 1440
    assert s["record_count"] == 3
    assert s["reading_days"] == 2
    assert s["average_daily_kwh"] == 90


def test_summary_for_one_building(data):
    s = analytics.summary(START, END, data["b"])
    assert s["total_kwh"] == 30
    assert s["record_count"] == 1


def test_daily_series_uses_gaps_not_zeros(data):
    d = analytics.daily_series(START, END)
    assert len(d["labels"]) == len(d["values"]) == 31
    assert d["values"][0] == 130
    assert d["values"][1] == 50
    assert d["values"][2] is None
    assert analytics.peak_day(d) == (date(2026, 1, 1), 130)


def test_monthly_series(data):
    m = analytics.monthly_series(date(2025, 12, 15), date(2026, 2, 10))
    assert m["labels"] == ["Dec 2025", "Jan 2026", "Feb 2026"]
    assert m["values"] == [10.0, 180.0, None]


def test_building_breakdown(data):
    rows = analytics.building_breakdown(START, END)
    assert [r["name"] for r in rows] == ["A", "B", "C"]
    a, b, c = rows
    assert a["total_kwh"] == 150 and a["records"] == 2 and a["average_kwh"] == 75
    assert a["share_pct"] == 83.3 and b["share_pct"] == 16.7
    assert c["total_kwh"] == 0 and c["records"] == 0 and c["share_pct"] == 0


def test_building_breakdown_for_one_building(data):
    rows = analytics.building_breakdown(START, END, data["a"])
    assert [r["name"] for r in rows] == ["A"]


def test_page_shows_real_values(user_client, data):
    html = user_client.get("/analytics/?date_from=2026-01-01&date_to=2026-01-31").get_data(as_text=True)
    assert "180.00" in html
    assert "₹1,440.00" in html
    assert "Download CSV" in html


def test_page_handles_no_data(user_client):
    response = user_client.get("/analytics/")
    assert response.status_code == 200
    assert "No consumption records in this period" in response.get_data(as_text=True)


def test_invalid_filters_are_ignored_and_range_is_limited(user_client):
    response = user_client.get("/analytics/?building_id=abc&date_from=zzz&date_to=0001-01-01")
    assert response.status_code == 200
    assert b"ignored" in response.data
    response = user_client.get("/analytics/?date_from=2000-01-01&date_to=2026-01-31")
    assert response.status_code == 200
    assert b"limited" in response.data


def test_csv_download_respects_filters(user_client, data):
    response = user_client.get(
        f"/analytics/export.csv?date_from=2026-01-01&date_to=2026-01-31&building_id={data['a']}"
    )
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]

    text = response.get_data(as_text=True).lstrip("\ufeff")
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[0][0] == "Date" and rows[0][1] == "Building"
    assert rows[1:] == [
        ["2026-01-01", "A", "100.00", "8.00", "800.00", ""],
        ["2026-01-02", "A", "50.00", "8.00", "400.00", ""],
    ]


def test_csv_neutralises_spreadsheet_formulas(user_client, app):
    bid = make_building("A")
    add_record(bid, date(2026, 1, 1), 10, remarks='=HYPERLINK("http://evil.example")')
    response = user_client.get("/analytics/export.csv?date_from=2026-01-01&date_to=2026-01-31")
    text = response.get_data(as_text=True)
    assert "'=HYPERLINK" in text
    assert ",=HYPERLINK" not in text and ',"=HYPERLINK' not in text