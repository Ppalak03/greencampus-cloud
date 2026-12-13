from datetime import date, timedelta

from sqlalchemy import and_, extract, func

from app.extensions import db
from app.models import Building, EnergyRecord


def _num(value):
    return float(value or 0)


def _conditions(start, end, building_id=None):
    conds = [EnergyRecord.reading_date >= start, EnergyRecord.reading_date <= end]
    if building_id is not None:
        conds.append(EnergyRecord.building_id == building_id)
    return conds


def summary(start, end, building_id=None):
    kwh, cost, count, days = (
        db.session.query(
            func.coalesce(func.sum(EnergyRecord.consumption_kwh), 0),
            func.coalesce(func.sum(EnergyRecord.estimated_cost), 0),
            func.count(EnergyRecord.id),
            func.count(func.distinct(EnergyRecord.reading_date)),
        )
        .filter(*_conditions(start, end, building_id))
        .one()
    )
    kwh = _num(kwh)
    return {
        "total_kwh": kwh,
        "total_cost": _num(cost),
        "record_count": count,
        "reading_days": days,
        "average_daily_kwh": kwh / days if days else 0.0,
    }


def daily_series(start, end, building_id=None):
    """kWh per day. Days with no readings are None (a gap), not zero."""
    rows = (
        db.session.query(EnergyRecord.reading_date, func.sum(EnergyRecord.consumption_kwh))
        .filter(*_conditions(start, end, building_id))
        .group_by(EnergyRecord.reading_date)
        .all()
    )
    by_day = {d: _num(v) for d, v in rows}
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    fmt = "%d %b %Y" if start.year != end.year else "%d %b"
    return {
        "dates": days,
        "labels": [d.strftime(fmt) for d in days],
        "values": [by_day.get(d) for d in days],
    }


def peak_day(daily):
    """(date, kWh) of the highest day, or None when there is no data."""
    best = None
    for day, value in zip(daily["dates"], daily["values"]):
        if value is not None and (best is None or value > best[1]):
            best = (day, value)
    return best


def monthly_series(start, end, building_id=None):
    """kWh per calendar month. Months at the edges of the range may be partial."""
    keys = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        keys.append((year, month))
        month += 1
        if month == 13:
            month, year = 1, year + 1

    year_col = extract("year", EnergyRecord.reading_date)
    month_col = extract("month", EnergyRecord.reading_date)
    rows = (
        db.session.query(year_col, month_col, func.sum(EnergyRecord.consumption_kwh))
        .filter(*_conditions(start, end, building_id))
        .group_by(year_col, month_col)
        .all()
    )
    by_month = {(int(y), int(m)): _num(v) for y, m, v in rows}
    return {
        "labels": [date(y, m, 1).strftime("%b %Y") for y, m in keys],
        "values": [by_month.get(k) for k in keys],
    }


def building_breakdown(start, end, building_id=None):
    """One row per building (including buildings with no readings), highest first."""
    total = func.coalesce(func.sum(EnergyRecord.consumption_kwh), 0)
    cost = func.coalesce(func.sum(EnergyRecord.estimated_cost), 0)
    query = (
        db.session.query(Building.id, Building.name, func.count(EnergyRecord.id), total, cost)
        .outerjoin(
            EnergyRecord,
            and_(
                EnergyRecord.building_id == Building.id,
                EnergyRecord.reading_date >= start,
                EnergyRecord.reading_date <= end,
            ),
        )
        .group_by(Building.id, Building.name)
    )
    if building_id is not None:
        query = query.filter(Building.id == building_id)

    rows = [
        {"id": bid, "name": name, "records": count, "total_kwh": _num(t), "total_cost": _num(c)}
        for bid, name, count, t, c in query.all()
    ]
    rows.sort(key=lambda r: (-r["total_kwh"], r["name"]))

    grand_total = sum(r["total_kwh"] for r in rows)
    for r in rows:
        r["average_kwh"] = r["total_kwh"] / r["records"] if r["records"] else 0.0
        r["share_pct"] = round(100 * r["total_kwh"] / grand_total, 1) if grand_total else 0.0
    return rows