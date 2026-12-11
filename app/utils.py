from decimal import Decimal
from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def admin_required(view):
    """Allow only logged-in administrators. Others get a 403 page."""
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def format_inr(value):
    """2000 -> ₹2,000.00 and 1234567.5 -> ₹12,34,567.50 (Indian digit grouping)."""
    amount = Decimal(str(value or 0)).quantize(Decimal("0.01"))
    sign = "-" if amount < 0 else ""
    whole, fraction = f"{abs(amount):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return f"{sign}₹{whole}.{fraction}"


def format_kwh(value):
    return f"{float(value or 0):,.2f}"