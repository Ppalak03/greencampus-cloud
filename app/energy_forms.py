from datetime import date, timedelta
from decimal import Decimal

from flask_wtf import FlaskForm
from sqlalchemy import or_
from wtforms import DateField, DecimalField, SelectField, StringField, SubmitField
from wtforms.validators import InputRequired, Length, NumberRange, Optional, ValidationError

from app.models import Building, EnergyRecord


class EnergyRecordForm(FlaskForm):
    building_id = SelectField("Building", coerce=int)
    reading_date = DateField("Reading date", validators=[InputRequired()])
    consumption_kwh = DecimalField(
        "Electricity consumption (kWh)",
        places=2,
        validators=[InputRequired(), NumberRange(min=0, max=100000)],
    )
    electricity_rate = DecimalField(
        "Rate per kWh (₹)",
        places=2,
        default=Decimal("8.00"),
        validators=[InputRequired(), NumberRange(min=Decimal("0.01"), max=100)],
    )
    remarks = StringField("Remarks (optional)", validators=[Optional(), Length(max=255)])
    submit = SubmitField("Save record")

    def __init__(self, *args, record_id=None, current_building_id=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.record_id = record_id  # set when editing, so the duplicate check ignores itself
        # Only active buildings can receive readings (plus the record's own building when editing)
        buildings = (
            Building.query
            .filter(or_(Building.status == "active", Building.id == current_building_id))
            .order_by(Building.name)
            .all()
        )
        self.building_id.choices = [(b.id, b.name) for b in buildings]

    def validate_reading_date(self, field):
        day = field.data
        if day is None:
            return
        if day < date(2000, 1, 1):
            raise ValidationError("Reading date is too far in the past.")
        if day > date.today() + timedelta(days=1):
            raise ValidationError("Reading date cannot be in the future.")

        building = self.building_id.data
        if building is None:
            return
        query = EnergyRecord.query.filter_by(building_id=building, reading_date=day)
        if self.record_id is not None:
            query = query.filter(EnergyRecord.id != self.record_id)
        if query.first():
            raise ValidationError(
                "A reading for this building on this date already exists. Edit that record instead."
            )