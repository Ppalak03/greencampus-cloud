from datetime import date
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Building, EnergyRecord, User
from app.services.calculations import calculate_cost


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


def make_building(name="Library", status="active"):
    building = Building(name=name, building_type="Library", status=status)
    db.session.add(building)
    db.session.commit()
    return building.id


def add_record(building_id, day, kwh=100, rate=8, remarks=None):
    record = EnergyRecord(
        building_id=building_id, reading_date=day, consumption_kwh=kwh,
        electricity_rate=rate, estimated_cost=calculate_cost(kwh, rate), remarks=remarks,
    )
    db.session.add(record)
    db.session.commit()
    return record.id


def form_data(bid, **override):
    data = {
        "building_id": str(bid), "reading_date": "2026-01-15",
        "consumption_kwh": "250", "electricity_rate": "8", "remarks": "",
    }
    data.update(override)
    return data


def test_energy_pages_require_login(client):
    assert client.get("/energy/").status_code == 302
    assert client.get("/energy/new").status_code == 302


def test_regular_user_can_view_but_not_modify(user_client):
    bid = make_building()
    rid = add_record(bid, date(2026, 1, 10), remarks="visible-remark")
    page = user_client.get("/energy/").get_data(as_text=True)
    assert "visible-remark" in page
    assert "Add record" not in page

    assert user_client.get("/energy/new").status_code == 403
    assert user_client.post("/energy/new", data=form_data(bid)).status_code == 403
    assert user_client.post(f"/energy/{rid}/edit", data=form_data(bid)).status_code == 403
    assert user_client.post(f"/energy/{rid}/delete").status_code == 403
    assert EnergyRecord.query.count() == 1


def test_admin_creates_record_with_correct_cost(admin_client):
    bid = make_building()
    response = admin_client.post("/energy/new", data=form_data(bid), follow_redirects=True)
    assert b"Record saved" in response.data
    record = EnergyRecord.query.one()
    assert record.building_id == bid
    assert float(record.consumption_kwh) == 250
    assert float(record.estimated_cost) == 2000.00  # 250 x 8


def test_values_are_rounded_before_cost_is_calculated(admin_client):
    bid = make_building()
    admin_client.post("/energy/new", data=form_data(bid, consumption_kwh="10.555"))
    record = EnergyRecord.query.one()
    assert float(record.consumption_kwh) == 10.56
    assert float(record.estimated_cost) == 84.48  # 10.56 x 8


@pytest.mark.parametrize("field,value", [
    ("consumption_kwh", "-1"),
    ("consumption_kwh", "abc"),
    ("consumption_kwh", "nan"),
    ("consumption_kwh", "100001"),
    ("consumption_kwh", ""),
    ("electricity_rate", "0"),
    ("electricity_rate", "-8"),
    ("electricity_rate", "abc"),
    ("reading_date", ""),
    ("reading_date", "2999-01-01"),
    ("reading_date", "not-a-date"),
    ("building_id", "9999"),
    ("building_id", "abc"),
])
def test_invalid_values_rejected(admin_client, field, value):
    bid = make_building()
    response = admin_client.post("/energy/new", data=form_data(bid, **{field: value}))
    assert response.status_code == 200
    assert EnergyRecord.query.count() == 0


def test_duplicate_building_and_date_rejected(admin_client):
    bid = make_building()
    admin_client.post("/energy/new", data=form_data(bid))
    response = admin_client.post("/energy/new", data=form_data(bid))
    assert b"already exists" in response.data
    assert EnergyRecord.query.count() == 1


def test_record_is_linked_to_the_chosen_building(admin_client):
    first = make_building("Library")
    second = make_building("Lab")
    admin_client.post("/energy/new", data=form_data(second))
    record = EnergyRecord.query.one()
    assert record.building_id == second
    assert record.building_id != first


def test_inactive_building_cannot_receive_readings(admin_client):
    bid = make_building("Closed block", status="inactive")
    make_building("Open block")  # so the form has at least one choice
    admin_client.post("/energy/new", data=form_data(bid))
    assert EnergyRecord.query.count() == 0


def test_admin_edits_record_and_cost_is_recalculated(admin_client):
    bid = make_building()
    rid = add_record(bid, date(2026, 1, 15), kwh=250, rate=8)
    data = form_data(bid, consumption_kwh="300", electricity_rate="9", remarks="corrected")
    response = admin_client.post(f"/energy/{rid}/edit", data=data, follow_redirects=True)
    assert b"Record updated" in response.data
    record = db.session.get(EnergyRecord, rid)
    assert float(record.consumption_kwh) == 300
    assert float(record.estimated_cost) == 2700.00
    assert record.remarks == "corrected"


def test_edit_cannot_move_record_onto_an_existing_date(admin_client):
    bid = make_building()
    add_record(bid, date(2026, 1, 1))
    second = add_record(bid, date(2026, 1, 2))
    response = admin_client.post(
        f"/energy/{second}/edit", data=form_data(bid, reading_date="2026-01-01")
    )
    assert b"already exists" in response.data
    assert db.session.get(EnergyRecord, second).reading_date == date(2026, 1, 2)


def test_admin_deletes_record(admin_client):
    bid = make_building()
    rid = add_record(bid, date(2026, 1, 1))
    response = admin_client.post(f"/energy/{rid}/delete", follow_redirects=True)
    assert b"Record deleted" in response.data
    assert db.session.get(EnergyRecord, rid) is None


def test_filter_by_building(admin_client):
    alpha = make_building("Alpha")
    beta = make_building("Beta")
    add_record(alpha, date(2026, 1, 1), remarks="alpha-rec")
    add_record(beta, date(2026, 1, 1), remarks="beta-rec")
    page = admin_client.get(f"/energy/?building_id={alpha}").get_data(as_text=True)
    assert "alpha-rec" in page
    assert "beta-rec" not in page


def test_filter_by_date_range(admin_client):
    bid = make_building()
    add_record(bid, date(2026, 1, 1), remarks="early-rec")
    add_record(bid, date(2026, 1, 5), remarks="middle-rec")
    add_record(bid, date(2026, 1, 10), remarks="late-rec")
    page = admin_client.get("/energy/?date_from=2026-01-02&date_to=2026-01-08").get_data(as_text=True)
    assert "middle-rec" in page
    assert "early-rec" not in page
    assert "late-rec" not in page


def test_search_by_remarks_and_building_name(admin_client):
    library = make_building("Library")
    lab = make_building("Lab")
    add_record(library, date(2026, 1, 1), remarks="r-lib")
    add_record(lab, date(2026, 1, 1), remarks="r-lab")

    page = admin_client.get("/energy/?q=library").get_data(as_text=True)
    assert "r-lib" in page and "r-lab" not in page

    page = admin_client.get("/energy/?q=r-lab").get_data(as_text=True)
    assert "r-lab" in page and "r-lib" not in page

    # a literal % must not act as a wildcard that matches everything
    page = admin_client.get("/energy/?q=%25").get_data(as_text=True)
    assert "r-lib" not in page and "r-lab" not in page


def test_totals_follow_the_filters(admin_client):
    a = make_building("A")
    b = make_building("B")
    add_record(a, date(2026, 1, 1), kwh=100)  # 800
    add_record(b, date(2026, 1, 1), kwh=50)   # 400
    assert "₹1,200.00" in admin_client.get("/energy/").get_data(as_text=True)
    page = admin_client.get(f"/energy/?building_id={a}").get_data(as_text=True)
    assert "₹800.00" in page
    assert "₹400.00" not in page


def test_invalid_filters_are_ignored(admin_client):
    make_building()
    url = "/energy/?building_id=abc&date_from=zzz&date_to=2026-13-45&page=-3"
    response = admin_client.get(url)
    assert response.status_code == 200
    assert b"ignored" in response.data
    assert admin_client.get("/energy/?building_id=99999999999").status_code == 200


def test_pagination(admin_client):
    bid = make_building()
    for day in range(1, 21):
        add_record(bid, date(2026, 1, day))
    assert "Page 1 of 2" in admin_client.get("/energy/").get_data(as_text=True)
    assert "Page 2 of 2" in admin_client.get("/energy/?page=2").get_data(as_text=True)