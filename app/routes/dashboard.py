from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.services import recommendations as rec_service
from app.services import stats

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@bp.route("/dashboard")
@login_required
def index():
    summary = stats.get_summary()
    chart_data = {
        "daily": stats.daily_series(30),
        "monthly": stats.monthly_series(6),
        "buildings": stats.building_series(),
    }
    top_recommendations = [r for r in rec_service.generate() if not r.is_note][:3]
    return render_template(
        "dashboard.html",
        summary=summary,
        chart_data=chart_data,
        recent=stats.recent_records(8),
        recommendations=top_recommendations,
    )


@bp.route("/profile")
@login_required
def profile():
    return render_template("profile.html")