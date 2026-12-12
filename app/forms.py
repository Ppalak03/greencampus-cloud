from flask_wtf import FlaskForm
from sqlalchemy import func
from wtforms import (
    DecimalField, PasswordField, SelectField, StringField, SubmitField, TextAreaField,
)
from wtforms.validators import (
    DataRequired, Email, EqualTo, Length, NumberRange, Optional, ValidationError,
)

from app.models import Building, User

BUILDING_TYPES = [
    "Academic", "Administrative", "Laboratory", "Library",
    "Hostel", "Canteen", "Sports", "Other",
]


class RegisterForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField(
        "Confirm password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Create account")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data.strip().lower()).first():
            raise ValidationError("An account with this email already exists.")

    def validate_password(self, field):
        value = field.data or ""
        if not (any(c.isalpha() for c in value) and any(c.isdigit() for c in value)):
            raise ValidationError("Password must contain at least one letter and one number.")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log in")


class BuildingForm(FlaskForm):
    name = StringField("Building name", validators=[DataRequired(), Length(min=2, max=100)])
    building_type = SelectField(
        "Building type", choices=[(t, t) for t in BUILDING_TYPES], validators=[DataRequired()]
    )
    description = TextAreaField("Description", validators=[Optional(), Length(max=500)])
    location = StringField("Location", validators=[Optional(), Length(max=150)])
    status = SelectField(
        "Status", choices=[("active", "Active"), ("inactive", "Inactive")], default="active"
    )
    monthly_threshold_kwh = DecimalField(
        "Monthly threshold (kWh)",
        places=2,
        validators=[Optional(), NumberRange(min=0, max=10000000)],
    )
    submit = SubmitField("Save building")

    def __init__(self, *args, building_id=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.building_id = building_id  # set when editing, so the name check ignores itself

    def validate_name(self, field):
        query = Building.query.filter(func.lower(Building.name) == field.data.strip().lower())
        if self.building_id is not None:
            query = query.filter(Building.id != self.building_id)
        if query.first():
            raise ValidationError("A building with this name already exists.")