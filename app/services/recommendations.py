from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

from app.extensions import db
from app.models import Building, EnergyRecord

# ---- Rule settings (change these numbers to tune the rules) ----
WINDOW_DAYS = 30          # length of each comparison period
MIN_READINGS = 10         # readings needed in a period before rules are applied
THRESHOLD_HIGH_OVER = 0.20
INCREASE_MEDIUM = 0.15
INCREASE_HIGH = 0.30
CONSISTENT_SHARE = 0.70
EFFICIENT_RATIO = 0.80

OBSERVATION = "Estimated observation (not verified)"
PRIORITY_RANK = {"High": 0, "Medium": 1, "Low": 2}
PRIORITY_CLASS = {"High": "text-bg-danger", "Medium": "text-bg-warning", "Low": "text-bg-secondary"}
NOTE_RULES = {"no_threshold", "insufficient_data"}

RULE_SETTINGS = {
    "window_days": WINDOW_DAYS,
    "min_readings": MIN_READINGS,
    "threshold_high_pct": int(THRESHOLD_HIGH_OVER * 100),
    "increase_medium_pct": int(INCREASE_MEDIUM * 100),
    "increase_high_pct": int(INCREASE_HIGH * 100),
    "consistent_pct": int(CONSISTENT_SHARE * 100),
    "efficient_pct": int(EFFICIENT_RATIO * 100),
}


@dataclass(frozen=True)
class Recommendation:
    rule: str
    title: str
    description: str
    building_id: int
    building_name: str
    reason: str
    action: str
    priority: str
    observation: str = OBSERVATION

    @property
    def is_note(self):
        return self.rule in NOTE_RULES

    @property
    def priority_class(self):
        return PRIORITY_CLASS[self.priority]


def windows(today=None):
    """Returns (current_start, previous_start, previous_end). The current window ends today."""
    today = today or date.today()
    current_start = today - timedelta(days=WINDOW_DAYS - 1)
    previous_end = current_start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=WINDOW_DAYS - 1)
    return current_start, previous_start, previous_end


def _average(values):
    return sum(values) / len(values)


def _threshold(building):
    value = building.monthly_threshold_kwh
    if value is None or float(value) <= 0:
        return None
    return float(value)


def _make(rule, building, title, description, reason, action, priority):
    return Recommendation(
        rule=rule, title=title, description=description, building_id=building.id,
        building_name=building.name, reason=reason, action=action, priority=priority,
    )


# ---- One small function per rule ----

def _threshold_rule(b, cur):
    limit = _threshold(b)
    if limit is None:
        return None
    avg = _average(cur)
    estimate = avg * WINDOW_DAYS
    over = estimate / limit - 1
    if over <= 0:
        return None
    return _make(
        "threshold", b, "Estimated consumption above threshold",
        f"{b.name} is estimated to use about {estimate:,.0f} kWh over 30 days, "
        f"above its monthly threshold of {limit:,.0f} kWh.",
        f"Average of {avg:,.1f} kWh per day over {len(cur)} reading days in the last 30 days, "
        f"multiplied by 30, gives {estimate:,.0f} kWh. That is {over * 100:.0f}% above the threshold.",
        "Flagged for review. Check lighting, fans, computers and air-conditioning schedules "
        "with the facilities team. Treat this as a reason to inspect, not as proof of wastage.",
        "High" if over >= THRESHOLD_HIGH_OVER else "Medium",
    )


def _increase_rule(b, cur, prev):
    if len(prev) < MIN_READINGS:
        return None
    prev_avg = _average(prev)
    if prev_avg <= 0:
        return None
    cur_avg = _average(cur)
    change = cur_avg / prev_avg - 1
    if change < INCREASE_MEDIUM:
        return None
    return _make(
        "increase", b, "Consumption increased compared with the previous period",
        f"Average daily use at {b.name} rose by about {change * 100:.0f}% compared with the 30 days before.",
        f"Average daily consumption went from {prev_avg:,.1f} kWh (previous 30 days, "
        f"{len(prev)} reading days) to {cur_avg:,.1f} kWh (last 30 days, {len(cur)} reading days).",
        "Consider an energy audit. First check whether the rise has a known cause, such as events, "
        "new equipment, longer opening hours or a changed timetable.",
        "High" if change >= INCREASE_HIGH else "Medium",
    )


def _consistent_rule(b, cur):
    limit = _threshold(b)
    if limit is None:
        return None
    allowance = limit / WINDOW_DAYS
    above = sum(1 for v in cur if v > allowance)
    share = above / len(cur)
    if share < CONSISTENT_SHARE:
        return None
    return _make(
        "consistent", b, "Consistently high daily usage",
        f"{b.name} was above its daily allowance on most days of the last 30 days.",
        f"{above} of {len(cur)} reading days ({share * 100:.0f}%) were above the daily allowance of "
        f"{allowance:,.1f} kWh (monthly threshold ÷ 30).",
        "Check whether lighting, fans and computers are left on when rooms are empty, "
        "and review air-conditioning settings and operating hours.",
        "Medium",
    )


def _efficient_rule(b, cur):
    limit = _threshold(b)
    if limit is None:
        return None
    estimate = _average(cur) * WINDOW_DAYS
    if estimate > limit * EFFICIENT_RATIO:
        return None
    return _make(
        "efficient", b, "Lower consumption than its threshold",
        f"{b.name} is using noticeably less than its threshold and may be a useful example of efficient usage.",
        f"Estimated 30-day consumption of {estimate:,.0f} kWh is {estimate / limit * 100:.0f}% of "
        f"its monthly threshold of {limit:,.0f} kWh.",
        "Note what this building does well, such as schedules or equipment, and see whether "
        "other buildings can learn from it. Confirm with a site check before drawing conclusions.",
        "Low",
    )


def _no_threshold(b):
    return _make(
        "no_threshold", b, "No monthly threshold set",
        f"{b.name} has no monthly threshold, so threshold-based checks cannot run.",
        "The threshold, consistently-high and efficient-usage rules all need a threshold to compare against.",
        "An administrator can set a monthly threshold (kWh) when editing the building.",
        "Low",
    )


def _insufficient(b, count):
    return _make(
        "insufficient_data", b, "More readings needed",
        f"{b.name} has {count} reading(s) in the last 30 days. At least {MIN_READINGS} are needed "
        "before consumption rules can run.",
        "Rules that compare consumption were skipped for this building.",
        "Enter the missing daily readings on the Add record page.",
        "Low",
    )


def generate(today=None):
    """Apply every rule to every active building. Returns a sorted list of Recommendation."""
    today = today or date.today()
    current_start, previous_start, _ = windows(today)

    rows = (
        db.session.query(EnergyRecord.building_id, EnergyRecord.reading_date, EnergyRecord.consumption_kwh)
        .filter(EnergyRecord.reading_date >= previous_start, EnergyRecord.reading_date <= today)
        .all()
    )
    current, previous = defaultdict(list), defaultdict(list)
    for building_id, day, kwh in rows:
        (current if day >= current_start else previous)[building_id].append(float(kwh))

    items = []
    for b in Building.query.filter_by(status="active").order_by(Building.name).all():
        cur, prev = current[b.id], previous[b.id]
        found = []
        if len(cur) < MIN_READINGS:
            found.append(_insufficient(b, len(cur)))
        else:
            for rec in (_threshold_rule(b, cur), _increase_rule(b, cur, prev), _consistent_rule(b, cur)):
                if rec:
                    found.append(rec)
            if not any(r.rule == "increase" for r in found):  # avoid contradicting messages
                efficient = _efficient_rule(b, cur)
                if efficient:
                    found.append(efficient)
        if _threshold(b) is None:
            found.append(_no_threshold(b))
        items.extend(found)

    items.sort(key=lambda r: (r.is_note, PRIORITY_RANK[r.priority], r.building_name, r.rule))
    return items