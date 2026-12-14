import re
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy.exc import OperationalError

from app import create_app
from app.extensions import db
from app.models import Building, EnergyRecord, User
from app.services import login_guard
from app.services.calculations import calculate_cost
from config import TestConfig

INLINE_STYLE = re.compile(r"\sstyle\s*=", re.IGNORECASE)
INLINE_HANDLER = re.compile(r"\son[a-z]+\s*=", re.IGNORECASE)


# ---------- helpers ----------

def make_user(email="a@example.com", role="user", password="Secret123"):
    user = User(name="Tester", email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def login(client, email="a@example.com", password="Secret123"):
    return client.post("/login", data={"email": email, "password": password})


@pytest.fixture
def admin_client(app, client):
    make_user("admin@example.com", "admin")
    login(client, "admin@example.com")
    return client


def make_building(name="Library"):
    building = Building(name=name, building_type="Library")
    db.session.add(building)
    db.session.commit()
    return building.id


def add_record(building_id, remarks=None):
    record = EnergyRecord(
        building_id=building_id, reading_date=date(2026, 1, 1), consumption_kwh=100,
        electricity_rate=8, estimated_cost=calculate_cost(100, 8), remarks=remarks,
    )
    db.session.add(record)
    db.session.commit()
    return record.id


# ---------- headers and cookies ----------

def test_security_headers_are_sent(client):
    headers = client.get("/login").headers
    csp = headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "object-src 'none'" in csp
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert "Referrer-Policy" in headers


def test_html_pages_are_not_cached(client):
    assert client.get("/login").headers["Cache-Control"] == "no-store"


def test_hsts_is_sent_only_when_secure_cookies_are_enabled(client):
    class ProductionLike(TestConfig):
        SESSION_COOKIE_SECURE = True

    assert "Strict-Transport-Security" not in client.get("/health").headers
    secure_client = create_app(ProductionLike).test_client()
    assert "Strict-Transport-Security" in secure_client.get("/health").headers


def test_session_cookie_is_httponly_and_samesite(client):
    make_user()
    response = login(client)
    cookies = [c for c in response.headers.getlist("Set-Cookie") if c.startswith("session=")]
    assert cookies
    assert "HttpOnly" in cookies[0]
    assert "SameSite=Lax" in cookies[0]


# ---------- access control ----------

def test_every_private_route_requires_login(app, client):
    public = {"static", "health", "health_db", "auth.login", "auth.register"}
    checked = 0
    for rule in app.url_map.iter_rules():
        if rule.endpoint in public:
            continue
        path = re.sub(r"<[^>]+>", "1", rule.rule)
        method = "GET" if "GET" in rule.methods else "POST"
        response = client.open(path, method=method)
        assert response.status_code == 302, f"{method} {path} is not protected"
        assert "/login" in response.headers["Location"], f"{method} {path}"
        checked += 1
    assert checked >= 15


# ---------- CSRF ----------

class CsrfConfig(TestConfig):
    WTF_CSRF_ENABLED = True


@pytest.fixture
def csrf_client():
    app = create_app(CsrfConfig)
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


REGISTER_DATA = {"name": "Asha", "email": "a@example.com",
                 "password": "Secret123", "confirm_password": "Secret123"}


def test_form_without_csrf_token_is_rejected(csrf_client):
    response = csrf_client.post("/register", data=REGISTER_DATA)
    assert response.status_code == 400
    assert User.query.count() == 0


def test_form_with_csrf_token_is_accepted(csrf_client):
    html = csrf_client.get("/register").get_data(as_text=True)
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)
    response = csrf_client.post("/register", data={**REGISTER_DATA, "csrf_token": token})
    assert response.status_code == 302
    assert User.query.count() == 1


# ---------- login protection ----------

def test_repeated_failures_lock_the_login(client):
    make_user()
    for _ in range(5):
        assert login(client, password="WrongPass1").status_code == 200
    blocked = login(client, password="Secret123")  # even the correct password is refused now
    assert blocked.status_code == 429
    assert b"Too many failed login attempts" in blocked.data


def test_lockout_applies_to_one_account_only(client):
    make_user("a@example.com")
    make_user("b@example.com")
    for _ in range(5):
        login(client, "a@example.com", "WrongPass1")
    assert login(client, "a@example.com").status_code == 429
    assert login(client, "b@example.com").status_code == 302


def test_successful_login_clears_failed_attempts(client):
    make_user()
    for _ in range(4):
        login(client, password="WrongPass1")
    assert login(client).status_code == 302          # success resets the counter
    client.post("/logout")
    for _ in range(4):
        login(client, password="WrongPass1")
    assert login(client).status_code == 302          # still not locked


def test_failed_attempts_expire_after_the_window():
    for _ in range(login_guard.MAX_ATTEMPTS):
        login_guard.record_failure("a@example.com", "1.2.3.4", now=1000)
    assert login_guard.is_blocked("a@example.com", "1.2.3.4", now=1000 + login_guard.WINDOW_SECONDS - 1)
    assert not login_guard.is_blocked("a@example.com", "1.2.3.4", now=1000 + login_guard.WINDOW_SECONDS + 1)


def test_unknown_email_and_wrong_password_look_the_same(client):
    make_user()
    wrong_password = login(client, password="WrongPass1")
    unknown_email = login(client, email="nobody@example.com")
    assert wrong_password.status_code == unknown_email.status_code == 200
    assert b"Invalid email or password" in wrong_password.data
    assert b"Invalid email or password" in unknown_email.data


# ---------- error handling and input handling ----------

def test_database_outage_shows_a_friendly_page(app, client):
    @app.route("/boom")
    def boom():
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    response = client.get("/boom")
    assert response.status_code == 503
    assert b"temporarily unavailable" in response.data
    assert b"connection refused" not in response.data


def test_stored_html_is_escaped(admin_client):
    bid = make_building()
    add_record(bid, remarks="<script>alert(1)</script>")
    html = admin_client.get("/energy/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_sql_injection_attempt_is_harmless(admin_client):
    make_building()
    response = admin_client.get("/energy/?q=%27%3B+DROP+TABLE+users%3B--")
    assert response.status_code == 200
    assert User.query.count() == 1
    assert Building.query.count() == 1


# ---------- the CSP only works if pages have no inline code ----------

def test_private_pages_have_no_inline_styles_or_handlers(admin_client):
    with_records = make_building("Library")
    empty = make_building("Spare block")
    rid = add_record(with_records)
    paths = [
        "/dashboard", "/buildings/", f"/buildings/{with_records}", f"/buildings/{empty}",
        "/buildings/new", f"/buildings/{with_records}/edit", "/energy/", "/energy/new",
        f"/energy/{rid}/edit", "/analytics/", "/recommendations/", "/profile",
    ]
    for path in paths:
        response = admin_client.get(path)
        assert response.status_code == 200, path
        html = response.get_data(as_text=True)
        assert not INLINE_STYLE.search(html), f"inline style on {path}"
        assert not INLINE_HANDLER.search(html), f"inline event handler on {path}"


def test_public_pages_have_no_inline_styles_or_handlers(client):
    for path in ["/login", "/register", "/does-not-exist"]:
        html = client.get(path).get_data(as_text=True)
        assert not INLINE_STYLE.search(html), path
        assert not INLINE_HANDLER.search(html), path


# ---------- secrets ----------

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"venv", ".venv", "env", ".git", "__pycache__", ".pytest_cache", "node_modules"}
TEXT_SUFFIXES = {".py", ".md", ".txt", ".yml", ".yaml", ".html", ".js", ".css", ".example",
                 ".ini", ".cfg", ".toml", ".json", ".sh", ""}
DB_URL = re.compile(r"postgres(?:ql)?(?:\+\w+)?://([^:\s/]+):([^@\s]+)@([^\s/]+)")
PLACEHOLDERS = {"PASSWORD", "password", "YOUR_PASSWORD", "your-password", "<password>"}


def test_no_database_credentials_in_project_files():
    offenders = []
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        if not path.is_file() or path.name == ".env" or path.suffix not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for match in DB_URL.finditer(text):
            if match.group(2) not in PLACEHOLDERS:
                offenders.append(str(relative))
    assert offenders == [], f"Possible database password in: {offenders}"


def test_env_file_is_gitignored():
    lines = [line.strip() for line in (ROOT / ".gitignore").read_text().splitlines()]
    assert ".env" in lines