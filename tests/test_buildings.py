from datetime import date

import pytest

from app.extensions import db
from app.models import Building, EnergyRecord, User
from app.services.calculations import calculate_cost

FORM = {
    "name": "Hostel A", "building_type": "Hostel", "description": "Boys hostel",
    "location": "East Campus", "status": "active", "monthly_threshold_kwh": "900",
}


def make_user(email, role):
    user = User(name="Test " + role, email=email, role=role)
    user.set_password("Secret123")
    db.session.add(user)
    db.session.commit()


def do_login(client, email):
    client.post("/login", data={"email": email, "password": "Secret123"})


@pytest.fixture
def admin_client(app, client):
    make_user("admin@example.com", "admin")
    do_login(client, "admin@example.com")
    return client


@pytest.fixture
def user_client(app, client):
    make_user("user@example.com", "user")
    do_login(client, "user@example.com")
    return client


def make_building(name="Library"):
    building = Building(name=name, building_type="Library")
    db.session.add(building)
    db.session.commit()
    return building.id


def add_record(building_id, day, kwh, rate=8):
    db.session.add(EnergyRecord(
        building_id=building_id, reading_date=day, consumption_kwh=kwh,
        electricity_rate=rate, estimated_cost=calculate_cost(kwh, rate),
    ))
    db.session.commit()


def test_buildings_require_login(client):
    assert client.get("/buildings/").status_code == 302
    assert client.get("/buildings/new").status_code == 302


def test_regular_user_can_view_but_not_modify(user_client):
    bid = make_building("Library")
    page = user_client.get("/buildings/").get_data(as_text=True)
    assert "Library" in page
    assert "Add building" not in page
    assert user_client.get(f"/buildings/{bid}").status_code == 200

    assert user_client.get("/buildings/new").status_code == 403
    assert user_client.post("/buildings/new", data=FORM).status_code == 403
    assert Building.query.count() == 1

    changed = {**FORM, "name": "Hacked"}
    assert user_client.post(f"/buildings/{bid}/edit", data=changed).status_code == 403
    assert db.session.get(Building, bid).name == "Library"

    assert user_client.post(f"/buildings/{bid}/delete").status_code == 403
    assert db.session.get(Building, bid) is not None


def test_admin_creates_building(admin_client):
    response = admin_client.post("/buildings/new", data=FORM, follow_redirects=True)
    assert b"was created" in response.data
    building = Building.query.filter_by(name="Hostel A").one()
    assert building.location == "East Campus"
    assert building.status == "active"
    assert float(building.monthly_threshold_kwh) == 900


@pytest.mark.parametrize("field,value", [
    ("name", ""),
    ("monthly_threshold_kwh", "-5"),
    ("monthly_threshold_kwh", "abc"),
    ("building_type", "Spaceport"),
])
def test_invalid_building_rejected(admin_client, field, value):
    response = admin_client.post("/buildings/new", data={**FORM, field: value})
    assert response.status_code == 200
    assert Building.query.count() == 0


def test_duplicate_name_rejected_ignoring_case(admin_client):
    make_building("Library")
    response = admin_client.post("/buildings/new", data={**FORM, "name": "library"})
    assert b"already exists" in response.data
    assert Building.query.count() == 1


def test_admin_edits_building(admin_client):
    bid = make_building("Library")
    page = admin_client.get(f"/buildings/{bid}/edit").get_data(as_text=True)
    assert 'value="Library"' in page

    data = {**FORM, "name": "Library", "building_type": "Library",
            "location": "New wing", "status": "inactive"}
    response = admin_client.post(f"/buildings/{bid}/edit", data=data, follow_redirects=True)
    assert b"was updated" in response.data
    building = db.session.get(Building, bid)
    assert building.location == "New wing"
    assert building.status == "inactive"


def test_detail_page_shows_statistics(admin_client):
    bid = make_building("Library")
    add_record(bid, date(2026, 12, 1), 100)
    add_record(bid, date(2026, 12, 2), 50)
    page = admin_client.get(f"/buildings/{bid}").get_data(as_text=True)
    assert "150.00" in page
    assert "₹1,200.00" in page


def test_delete_building_without_records(admin_client):
    bid = make_building("Temporary")
    response = admin_client.post(f"/buildings/{bid}/delete", follow_redirects=True)
    assert b"was deleted" in response.data
    assert db.session.get(Building, bid) is None


def test_delete_blocked_when_records_exist(admin_client):
    bid = make_building("Library")
    add_record(bid, date(2026, 12, 1), 100)
    response = admin_client.post(f"/buildings/{bid}/delete", follow_redirects=True)
    assert b"cannot be deleted" in response.data
    assert db.session.get(Building, bid) is not None
    assert EnergyRecord.query.count() == 1


def test_unknown_building_returns_404(user_client):
    assert user_client.get("/buildings/9999").status_code == 404