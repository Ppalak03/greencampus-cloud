from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.forms import LoginForm, RegisterForm
from app.models import User
from app.services import login_guard

bp = Blueprint("auth", __name__)

# Used so that unknown emails take as long to check as real ones
DUMMY_HASH = generate_password_hash("not-a-real-password")


def _safe_next(target):
    """Accept only paths on this site (blocks redirects to other websites)."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return None


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        # role is always "user": it is never read from the form
        user = User(
            name=form.name.data.strip(),
            email=form.email.data.strip().lower(),
            role="user",
        )
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("An account with this email already exists.", "danger")
            return render_template("register.html", form=form)
        flash("Account created. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        ip = request.remote_addr or "unknown"

        if login_guard.is_blocked(email, ip):
            flash("Too many failed login attempts. Please wait a few minutes and try again.", "danger")
            return render_template("login.html", form=form), 429

        user = User.query.filter_by(email=email).first()
        if user:
            valid = user.check_password(form.password.data)
        else:
            check_password_hash(DUMMY_HASH, form.password.data)
            valid = False

        if valid:
            login_guard.reset(email, ip)
            login_user(user)
            session.permanent = True
            return redirect(_safe_next(request.args.get("next")) or url_for("dashboard.index"))

        login_guard.record_failure(email, ip)
        flash("Invalid email or password.", "danger")

    return render_template("login.html", form=form)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))