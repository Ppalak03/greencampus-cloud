import csv
import io
from datetime import date, timedelta

from flask import Blueprint, Response, flash, render_template, request
from flask_login import login_required

from app.extensions import db
from app.models import Building, EnergyRecord
from app.services import analytics

bp = Blueprint("analytics", __name__, url_prefix="/analytics")

DEFAULT_DAYS = 90
MAX_DAYS = 366
MIN_DATE = date(2000, 1, 1)
MAX_DATE = date(2100, 12, 31)


def _parse_filters():
    """Read filters from the URL. Invalid values are ignored instead of trusted."""
    ignored = limited = False
    today = date.today()

    building_id = None
    raw = request.args.get("building_id", "").strip()
    if raw:
        if raw.isascii() and raw.isdigit() and len(raw) <= 9 and db.session.get(Building, int(raw)):
            building_id = int(raw)
        else:
            ignored = True

    def read_date(key):
        nonlocal ignored
        raw_value = request.args.get(key, "").strip()
        if not raw_value:
            return None
        try:
            parsed = date.fromisoformat(raw_value)
        except ValueError:
            ignored = True
            return None
        if not (MIN_DATE <= parsed <= MAX_DATE):
            ignored = True
            return None
        return parsed

    start = read_date("date_from")
    end = read_date("date_to") or today
    if start is None:
        start = end - timedelta(days=DEFAULT_DAYS - 1)
    if start > end:
        ignored = True
        start = end - timedelta(days=DEFAULT_DAYS - 1)
    if (end - start).days + 1 > MAX_DAYS:
        limited = True
        start = end - timedelta(days=MAX_DAYS - 1)

    return {"building_id": building_id, "start": start, "end": end,
            "ignored": ignored, "limited": limited}


def _url_args(f):
    args = {"date_from": f["start"].isoformat(), "date_to": f["end"].isoformat()}
    if f["building_id"] is not None:
        args["building_id"] = f["building_id"]
    return args


@bp.route("/")
@login_required
def index():
    f = _parse_filters()
    if f["ignored"]:
        flash("Some filters were not valid and were ignored.", "warning")
    if f["limited"]:
        flash(f"The date range is limited to {MAX_DAYS} days.", "warning")

    start, end, building_id = f["start"], f["end"], f["building_id"]
    summary = analytics.summary(start, end, building_id)
    daily = analytics.daily_series(start, end, building_id)
    monthly = analytics.monthly_series(start, end, building_id)
    breakdown = analytics.building_breakdown(start, end, building_id)

    peak = analytics.peak_day(daily)
    summary["peak_day"] = peak[0].strftime("%d %b %Y") if peak else None
    summary["peak_kwh"] = peak[1] if peak else 0.0
    top = breakdown[0] if breakdown and breakdown[0]["total_kwh"] > 0 else None
    summary["top_building"] = top["name"] if top else None
    summary["top_building_kwh"] = top["total_kwh"] if top else 0.0

    with_data = [r for r in breakdown if r["total_kwh"] > 0]
    chart_data = {
        "daily": {"labels": daily["labels"], "values": daily["values"]},
        "monthly": monthly,
        "buildings": {"labels": [r["name"] for r in breakdown],
                      "values": [r["total_kwh"] for r in breakdown]},
        "share": {"labels": [r["name"] for r in with_data],
                  "values": [r["total_kwh"] for r in with_data]},
    }

    return render_template(
        "analytics.html",
        summary=summary, breakdown=breakdown, chart_data=chart_data,
        buildings=Building.query.order_by(Building.name).all(),
        building_id=building_id, start=start, end=end, url_args=_url_args(f),
    )


def _csv_text(value):
    """Stop spreadsheet programs from running text such as =HYPERLINK(...) as a formula."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


@bp.route("/export.csv")
@login_required
def export_csv():
    f = _parse_filters()
    conds = [EnergyRecord.reading_date >= f["start"], EnergyRecord.reading_date <= f["end"]]
    if f["building_id"] is not None:
        conds.append(EnergyRecord.building_id == f["building_id"])

    rows = (
        db.session.query(
            EnergyRecord.reading_date, Building.name, EnergyRecord.consumption_kwh,
            EnergyRecord.electricity_rate, EnergyRecord.estimated_cost, EnergyRecord.remarks,
        )
        .join(Building, EnergyRecord.building_id == Building.id)
        .filter(*conds)
        .order_by(EnergyRecord.reading_date, Building.name)
        .all()
    )

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Date", "Building", "Consumption (kWh)", "Rate (INR per kWh)",
                     "Estimated cost (INR)", "Remarks"])
    for day, name, kwh, rate, cost, remarks in rows:
        writer.writerow([
            day.isoformat(), _csv_text(name), f"{kwh:.2f}", f"{rate:.2f}",
            f"{cost:.2f}", _csv_text(remarks),
        ])

    filename = f"greencampus_report_{f['start'].isoformat()}_to_{f['end'].isoformat()}.csv"
    response = Response("\ufeff" + buffer.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response