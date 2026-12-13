from datetime import date

from flask import Blueprint, render_template
from flask_login import login_required

from app.services import recommendations as rec_service

bp = Blueprint("recommendations", __name__, url_prefix="/recommendations")


@bp.route("/")
@login_required
def index():
    today = date.today()
    items = rec_service.generate(today)
    current_start, previous_start, previous_end = rec_service.windows(today)
    return render_template(
        "recommendations.html",
        recs=[r for r in items if not r.is_note],
        notes=[r for r in items if r.is_note],
        today=today, current_start=current_start,
        previous_start=previous_start, previous_end=previous_end,
        settings=rec_service.RULE_SETTINGS,
    )