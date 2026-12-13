from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models import Building, EnergyRecord, User
from app.services import recommendations as rec
from app.services.calculations import calculate_cost

TODAY = date(2026, 6, 30)
CUR = TODAY - timedelta(days=29)    # start of the last-30-days window
PREV = TODAY - timedelta(days=59)   # start of the previous 30 days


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


def make_building(name="Lab", threshold=None, status="active"):
    building = Building(name=name, building_type="Laboratory", status=status,
                        monthly_threshold_kwh=threshold)
    db.session.add(building)
    db.session.commit()
    return building.id


def fill(building_id, start, values):
    """One record per day, starting on `start`; `values` is the list of daily kWh."""
    for i, kwh in enumerate(values):
        db.session.add(EnergyRecord(
            building_id=building_id, reading_date=start + timedelta(days=i),
            consumption_kwh=kwh, electricity_rate=8, estimated_cost=calculate_cost(kwh, 8),
        ))
    db.session.commit()


def by_rule(items, rule):
    return [r for r in items if r.rule == rule]


def test_threshold_rule_high_priority(app):
    bid = make_building(threshold=1000)
    fill(bid, CUR, [41] * 30)           # 41 x 30 = 1230, which is 23% over
    found = by_rule(rec.generate(TODAY), "threshold")
    assert len(found) == 1
    assert found[0].priority == "High"
    assert found[0].building_name == "Lab"
    assert "23%" in found[0].reason


def test_threshold_rule_medium_priority(app):
    bid = make_building(threshold=1000)
    fill(bid, CUR, [35] * 30)           # 1050, which is 5% over
    found = by_rule(rec.generate(TODAY), "threshold")
    assert found[0].priority == "Medium"


@pytest.mark.parametrize("current_kwh,expected", [(36, "Medium"), (42, "High")])
def test_increase_rule(app, current_kwh, expected):
    bid = make_building()
    fill(bid, PREV, [30] * 30)
    fill(bid, CUR, [current_kwh] * 30)
    found = by_rule(rec.generate(TODAY), "increase")
    assert len(found) == 1
    assert found[0].priority == expected


def test_consistently_high_rule_fires(app):
    bid = make_building(threshold=900)  # daily allowance = 30 kWh
    fill(bid, CUR, [35] * 25 + [20] * 5)
    found = by_rule(rec.generate(TODAY), "consistent")
    assert len(found) == 1
    assert "25 of 30" in found[0].reason


def test_consistently_high_rule_does_not_fire_for_a_few_high_days(app):
    bid = make_building(threshold=900)
    fill(bid, CUR, [35] * 10 + [20] * 20)
    assert by_rule(rec.generate(TODAY), "consistent") == []


def test_efficient_usage_rule(app):
    bid = make_building(threshold=2000)
    fill(bid, CUR, [40] * 30)           # 1200, which is 60% of the threshold
    items = rec.generate(TODAY)
    efficient = by_rule(items, "efficient")
    assert len(efficient) == 1 and efficient[0].priority == "Low"
    assert by_rule(items, "threshold") == []


def test_too_few_readings_skips_the_rules(app):
    bid = make_building(threshold=1000)
    fill(bid, TODAY - timedelta(days=4), [500] * 5)   # huge values, but only 5 readings
    items = rec.generate(TODAY)
    assert [r.rule for r in items] == ["insufficient_data"]


def test_missing_threshold_is_reported(app):
    bid = make_building(threshold=None)
    fill(bid, CUR, [30] * 30)
    assert [r.rule for r in rec.generate(TODAY)] == ["no_threshold"]


def test_empty_database_gives_no_recommendations(app):
    assert rec.generate(TODAY) == []


def test_inactive_buildings_are_skipped(app):
    bid = make_building(threshold=1000, status="inactive")
    fill(bid, CUR, [41] * 30)
    assert rec.generate(TODAY) == []


def test_old_readings_outside_the_windows_are_ignored(app):
    bid = make_building(threshold=1000)
    fill(bid, TODAY - timedelta(days=129), [500] * 30)
    assert [r.rule for r in rec.generate(TODAY)] == ["insufficient_data"]


def test_results_are_sorted_by_priority_with_notes_last(app):
    a = make_building("A", threshold=1000)
    b = make_building("B", threshold=2000)
    make_building("C", threshold=500)    # no readings, so it only gets a data note
    fill(a, CUR, [41] * 30)              # threshold (High) and consistently high (Medium)
    fill(b, CUR, [40] * 30)              # efficient (Low)
    items = rec.generate(TODAY)
    assert [r.rule for r in items] == ["threshold", "consistent", "efficient", "insufficient_data"]
    assert items[-1].is_note


def test_every_item_is_labelled_as_an_estimate(app):
    a = make_building("A", threshold=1000)
    fill(a, CUR, [41] * 30)
    items = rec.generate(TODAY)
    assert items
    assert all(r.observation == "Estimated observation (not verified)" for r in items)


def test_recommendations_page_requires_login(client):
    assert client.get("/recommendations/").status_code == 302


def test_recommendations_page_shows_rule_results(user_client):
    bid = make_building(threshold=1000)
    fill(bid, date.today() - timedelta(days=29), [41] * 30)
    html = user_client.get("/recommendations/").get_data(as_text=True)
    assert "Estimated consumption above threshold" in html
    assert "Estimated observation (not verified)" in html


def test_recommendations_page_handles_empty_database(user_client):
    response = user_client.get("/recommendations/")
    assert response.status_code == 200
    assert b"No recommendations are triggered" in response.data


def test_dashboard_shows_recommendations(user_client):
    bid = make_building(threshold=1000)
    fill(bid, date.today() - timedelta(days=29), [41] * 30)
    html = user_client.get("/dashboard").get_data(as_text=True)
    assert "Estimated consumption above threshold" in html