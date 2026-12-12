from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import login_required
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.forms import BuildingForm
from app.models import Building, EnergyRecord
from app.utils import admin_required

bp = Blueprint("buildings", __name__, url_prefix="/buildings")


def _apply_form(form, building):
    building.name = form.name.data.strip()
    building.building_type = form.building_type.data
    building.description = (form.description.data or "").strip() or None
    building.location = (form.location.data or "").strip() or None
    building.status = form.status.data
    building.monthly_threshold_kwh = form.monthly_threshold_kwh.data


@bp.route("/")
@login_required
def list_buildings():
    rows = (
        db.session.query(
            Building,
            func.count(EnergyRecord.id),
            func.coalesce(func.sum(EnergyRecord.consumption_kwh), 0),
        )
        .outerjoin(EnergyRecord, EnergyRecord.building_id == Building.id)
        .group_by(Building.id)
        .order_by(Building.name)
        .all()
    )
    return render_template("buildings.html", rows=rows)


@bp.route("/<int:building_id>")
@login_required
def detail(building_id):
    building = db.get_or_404(Building, building_id)
    count, total_kwh, total_cost, last_reading = (
        db.session.query(
            func.count(EnergyRecord.id),
            func.coalesce(func.sum(EnergyRecord.consumption_kwh), 0),
            func.coalesce(func.sum(EnergyRecord.estimated_cost), 0),
            func.max(EnergyRecord.reading_date),
        )
        .filter(EnergyRecord.building_id == building.id)
        .one()
    )
    recent = (
        EnergyRecord.query.filter_by(building_id=building.id)
        .order_by(EnergyRecord.reading_date.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "building_detail.html",
        building=building, record_count=count, total_kwh=total_kwh,
        total_cost=total_cost, last_reading=last_reading, recent=recent,
    )


@bp.route("/new", methods=["GET", "POST"])
@admin_required
def create():
    form = BuildingForm()
    if form.validate_on_submit():
        building = Building()
        _apply_form(form, building)
        db.session.add(building)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("A building with this name already exists.", "danger")
            return render_template("building_form.html", form=form, title="Add building")
        flash(f'Building "{building.name}" was created.', "success")
        return redirect(url_for("buildings.detail", building_id=building.id))
    return render_template("building_form.html", form=form, title="Add building")


@bp.route("/<int:building_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(building_id):
    building = db.get_or_404(Building, building_id)
    form = BuildingForm(obj=building, building_id=building.id)
    if form.validate_on_submit():
        _apply_form(form, building)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("A building with this name already exists.", "danger")
            return render_template("building_form.html", form=form, title="Edit building")
        flash(f'Building "{building.name}" was updated.', "success")
        return redirect(url_for("buildings.detail", building_id=building.id))
    return render_template("building_form.html", form=form, title="Edit building")


@bp.route("/<int:building_id>/delete", methods=["POST"])
@admin_required
def delete(building_id):
    building = db.get_or_404(Building, building_id)
    record_count = EnergyRecord.query.filter_by(building_id=building.id).count()
    if record_count:
        flash(
            f'"{building.name}" has {record_count} consumption record(s) and cannot be deleted. '
            "Set its status to Inactive instead.",
            "danger",
        )
        return redirect(url_for("buildings.detail", building_id=building.id))

    name = building.name
    db.session.delete(building)
    try:
        db.session.commit()
    except IntegrityError:  # the database's own protection, if records appear in between
        db.session.rollback()
        flash(f'"{name}" could not be deleted because records depend on it.', "danger")
        return redirect(url_for("buildings.detail", building_id=building_id))
    flash(f'Building "{name}" was deleted.', "success")
    return redirect(url_for("buildings.list_buildings"))