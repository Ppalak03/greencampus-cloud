from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint("role IN ('admin', 'user')", name="ck_users_role"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == "admin"


class Building(db.Model):
    __tablename__ = "buildings"
    __table_args__ = (
        db.CheckConstraint("status IN ('active', 'inactive')", name="ck_buildings_status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    building_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(150))
    status = db.Column(db.String(20), nullable=False, default="active")
    monthly_threshold_kwh = db.Column(db.Numeric(10, 2))  # used by recommendation rules
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    # passive_deletes="all": let the database RESTRICT rule block deletion
    records = db.relationship(
        "EnergyRecord", back_populates="building", passive_deletes="all"
    )


class EnergyRecord(db.Model):
    __tablename__ = "energy_records"
    __table_args__ = (
        db.UniqueConstraint("building_id", "reading_date", name="uq_building_reading_date"),
        db.CheckConstraint("consumption_kwh >= 0", name="ck_energy_consumption_nonneg"),
        db.CheckConstraint("electricity_rate >= 0", name="ck_energy_rate_nonneg"),
    )

    id = db.Column(db.Integer, primary_key=True)
    building_id = db.Column(
        db.Integer, db.ForeignKey("buildings.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )
    consumption_kwh = db.Column(db.Numeric(10, 2), nullable=False)
    reading_date = db.Column(db.Date, nullable=False, index=True)
    electricity_rate = db.Column(db.Numeric(6, 2), nullable=False)
    estimated_cost = db.Column(db.Numeric(12, 2), nullable=False)
    remarks = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    building = db.relationship("Building", back_populates="records")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))