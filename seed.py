"""Fills the database with sample data. Safe to re-run: skips if buildings exist."""
import os
import random
from datetime import date, timedelta
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import Building, EnergyRecord, User
from app.services.calculations import calculate_cost

BUILDINGS = [
    # name, type, description, location, monthly threshold (kWh), typical daily kWh
    ("Computer Laboratory", "Laboratory", "Computer lab with 60 workstations", "Block B, Ground Floor", 1800, 65),
    ("Main Academic Building", "Academic", "Classrooms and faculty rooms", "Central Campus", 2500, 85),
    ("Library", "Library", "Central library and reading hall", "Near Main Gate", 1200, 40),
    ("Administration Building", "Administrative", "Offices and records section", "North Campus", 1000, 35),
]
RATE = Decimal("8.00")
DAYS = 60


def seed():
    app = create_app()
    with app.app_context():
        if Building.query.count() > 0:
            print("Buildings already exist. Nothing seeded.")
            return

        rng = random.Random(42)  # fixed seed -> same sample data every time
        today = date.today()

        for name, btype, desc, loc, threshold, base in BUILDINGS:
            building = Building(
                name=name, building_type=btype, description=desc,
                location=loc, monthly_threshold_kwh=threshold,
            )
            db.session.add(building)
            db.session.flush()  # gets building.id

            for offset in range(DAYS):
                day = today - timedelta(days=offset)
                factor = 0.6 if day.weekday() >= 5 else 1.0  # lower use on weekends
                kwh = Decimal(str(round(base * factor * rng.uniform(0.85, 1.15), 2)))
                db.session.add(EnergyRecord(
                    building_id=building.id, consumption_kwh=kwh, reading_date=day,
                    electricity_rate=RATE, estimated_cost=calculate_cost(kwh, RATE),
                    remarks="Sample data",
                ))

        admin_email = os.environ.get("ADMIN_EMAIL")
        admin_password = os.environ.get("ADMIN_PASSWORD")
        if admin_email and admin_password and not User.query.filter_by(email=admin_email).first():
            admin = User(name="Administrator", email=admin_email.lower(), role="admin")
            admin.set_password(admin_password)
            db.session.add(admin)
            print("Admin user created.")
        else:
            print("ADMIN_EMAIL / ADMIN_PASSWORD not set: admin user not created.")

        db.session.commit()
        print("Sample data added.")


if __name__ == "__main__":
    seed()