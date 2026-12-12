from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import contains_eager

from app.energy_forms import EnergyRecordForm
from app.extensions import db
from app.models import Building, EnergyRecord
from app.services.calculations import calculate_cost
from app.utils import admin_required, format_inr

bp = Blueprint("energy", __name__, url_prefix="/energy")
PER_PAGE = 15
TWO_PLACES = Decimal("0.01")


def _parse_filters():
    """Read the filters from the URL. Invalid values are ignored, not trusted."""
    filters = {}
    ignored = False

    raw = request.args.get("building_id", "").strip()
    if raw:
        if raw.isascii() and raw.isdigit() and len(raw) <= 9:
            filters["building_id"] = int(raw)
        else:
            ignored = True

    for key in ("date_from", "date_to"):
        raw = request.args.get(key, "").strip()
        if raw:
            try:
                filters[key] = date.fromisoformat(raw)
            except ValueError:
                ignored = True

    if "date_from" in filters and "date_to" in filters and filters["date_from"] > filters["date_to"]:
        del filters["date_from"], filters["date_to"]
        ignored = True

    q = request.args.get("q", "").strip()[:100]
    if q:
        filters["q"] = q
    return filters, ignored


def _conditions(filters):
    conds = []
    if "building_id" in filters:
        conds.append(EnergyRecord.building_id == filters["building_id"])
    if "date_from" in filters:
        conds.append(EnergyRecord.reading_date >= filters["date_from"])
    if "date_to" in filters:
        conds.append(EnergyRecord.reading_date <= filters["date_to"])
    if "q" in filters:
        safe = filters["q"].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{safe}%"
        conds.append(or_(
            EnergyRecord.remarks.ilike(pattern, escape="\\"),
            Building.name.ilike(pattern, escape="\\"),
        ))
    return conds


def _apply_form(form, record):
    # Round to 2 decimals first, so what is stored matches what the cost is calculated from
    kwh = form.consumption_kwh.data.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    rate = form.electricity_rate.data.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    record.building_id = form.building_id.data
    record.reading_date = form.reading_date.data
    record.consumption_kwh = kwh
    record.electricity_rate = rate
    record.estimated_cost = calculate_cost(kwh, rate)
    record.remarks = (form.remarks.data or "").strip() or None


@bp.route("/")
@login_required
def history():
    filters, ignored = _parse_filters()
    if ignored:
        flash("Some filters were not valid and were ignored.", "warning")
    conds = _conditions(filters)

    page = request.args.get("page", 1, type=int)
    query = (
        db.select(EnergyRecord)
        .join(EnergyRecord.building)
        .options(contains_eager(EnergyRecord.building))
        .where(*conds)
        .order_by(EnergyRecord.reading_date.desc(), EnergyRecord.id.desc())
    )
    pagination = db.paginate(query, page=page, per_page=PER_PAGE, error_out=False)

    count, total_kwh, total_cost = (
        db.session.query(
            func.count(EnergyRecord.id),
            func.coalesce(func.sum(EnergyRecord.consumption_kwh), 0),
            func.coalesce(func.sum(EnergyRecord.estimated_cost), 0),
        )
        .select_from(EnergyRecord)
        .join(Building, EnergyRecord.building_id == Building.id)
        .filter(*conds)
        .one()
    )

    url_args = {k: (v.isoformat() if isinstance(v, date) else v) for k, v in filters.items()}
    return render_template(
        "energy_records.html",
        pagination=pagination, buildings=Building.query.order_by(Building.name).all(),
        url_args=url_args, count=count, total_kwh=total_kwh, total_cost=total_cost,
    )


@bp.route("/new", methods=["GET", "POST"])
@admin_required
def create():
    form = EnergyRecordForm()
    if not form.building_id.choices:
        flash("Add an active building before recording consumption.", "warning")
        return redirect(url_for("buildings.list_buildings"))

    if form.validate_on_submit():
        record = EnergyRecord()
        _apply_form(form, record)
        db.session.add(record)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("A reading for this building on this date already exists.", "danger")
            return render_template("energy_form.html", form=form, title="Add energy record")
        flash(f"Record saved. Estimated cost: {format_inr(record.estimated_cost)}.", "success")
        return redirect(url_for("energy.history"))
    return render_template("energy_form.html", form=form, title="Add energy record")


@bp.route("/<int:record_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(record_id):
    record = db.get_or_404(EnergyRecord, record_id)
    form = EnergyRecordForm(
        obj=record, record_id=record.id, current_building_id=record.building_id
    )
    if form.validate_on_submit():
        _apply_form(form, record)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("A reading for this building on this date already exists.", "danger")
            return render_template("energy_form.html", form=form, title="Edit energy record")
        flash(f"Record updated. Estimated cost: {format_inr(record.estimated_cost)}.", "success")
        return redirect(url_for("energy.history"))
    return render_template("energy_form.html", form=form, title="Edit energy record")


@bp.route("/<int:record_id>/delete", methods=["POST"])
@admin_required
def delete(record_id):
    record = db.get_or_404(EnergyRecord, record_id)
    db.session.delete(record)
    db.session.commit()
    flash("Record deleted.", "success")
    return redirect(url_for("energy.history"))