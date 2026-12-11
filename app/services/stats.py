from datetime import date, timedelta

from sqlalchemy import extract, func
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import Building, EnergyRecord


def _num(value):
    return float(value or 0)


def _month_bounds(today):
    start = today.replace(day=1)
    next_start = (start + timedelta(days=32)).replace(day=1)
    return start, next_start


def building_totals():
    """[(building name, total kWh)] for every building, highest first."""
    total = func.coalesce(func.sum(EnergyRecord.consumption_kwh), 0)
    rows = (
        db.session.query(Building.name, total.label("total"))
        .outerjoin(EnergyRecord, EnergyRecord.building_id == Building.id)
        .group_by(Building.id, Building.name)
        .order_by(total.desc(), Building.name)
        .all()
    )
    return [(name, _num(t)) for name, t in rows]


def get_summary(today=None):
    today = today or date.today()
    month_start, next_month = _month_bounds(today)

    total_kwh, total_cost, record_count = db.session.query(
        func.coalesce(func.sum(EnergyRecord.consumption_kwh), 0),
        func.coalesce(func.sum(EnergyRecord.estimated_cost), 0),
        func.count(EnergyRecord.id),
    ).one()

    month_kwh = (
        db.session.query(func.coalesce(func.sum(EnergyRecord.consumption_kwh), 0))
        .filter(
            EnergyRecord.reading_date >= month_start,
            EnergyRecord.reading_date < next_month,
        )
        .scalar()
    )

    building_count = db.session.query(func.count(Building.id)).scalar()

    totals = building_totals()
    top = totals[0] if totals and totals[0][1] > 0 else None

    return {
        "total_kwh": total_kwh,
        "total_cost": total_cost,
        "record_count": record_count,
        "building_count": building_count,
        "month_kwh": month_kwh,
        "month_label": month_start.strftime("%B %Y"),
        "top_building": top[0] if top else None,
        "top_building_kwh": top[1] if top else 0,
    }


def daily_series(days=30, today=None):
    """Total kWh per day (all buildings) for the last `days` days, zeros included."""
    today = today or date.today()
    start = today - timedelta(days=days - 1)
    rows = (
        db.session.query(
            EnergyRecord.reading_date, func.sum(EnergyRecord.consumption_kwh)
        )
        .filter(EnergyRecord.reading_date >= start, EnergyRecord.reading_date <= today)
        .group_by(EnergyRecord.reading_date)
        .all()
    )
    by_day = {d: _num(v) for d, v in rows}
    all_days = [start + timedelta(days=i) for i in range(days)]
    return {
        "labels": [d.strftime("%d %b") for d in all_days],
        "values": [by_day.get(d, 0.0) for d in all_days],
    }


def monthly_series(months=6, today=None):
    """Total kWh per calendar month for the last `months` months, zeros included."""
    today = today or date.today()
    keys = []
    for i in range(months - 1, -1, -1):
        year, month = today.year, today.month - i
        while month <= 0:
            month += 12
            year -= 1
        keys.append((year, month))

    start = date(keys[0][0], keys[0][1], 1)
    year_col = extract("year", EnergyRecord.reading_date)
    month_col = extract("month", EnergyRecord.reading_date)
    rows = (
        db.session.query(year_col, month_col, func.sum(EnergyRecord.consumption_kwh))
        .filter(EnergyRecord.reading_date >= start)
        .group_by(year_col, month_col)
        .all()
    )
    by_month = {(int(y), int(m)): _num(v) for y, m, v in rows}
    return {
        "labels": [date(y, m, 1).strftime("%b %Y") for y, m in keys],
        "values": [by_month.get(k, 0.0) for k in keys],
    }


def building_series():
    totals = building_totals()
    return {"labels": [n for n, _ in totals], "values": [v for _, v in totals]}


def recent_records(limit=8):
    return (
        EnergyRecord.query.options(joinedload(EnergyRecord.building))
        .order_by(EnergyRecord.reading_date.desc(), EnergyRecord.id.desc())
        .limit(limit)
        .all()
    )