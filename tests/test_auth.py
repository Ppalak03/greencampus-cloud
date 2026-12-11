from app.extensions import db
from app.models import User
from app.utils import admin_required
import pytest

def register(client, email="a@example.com", password="Secret123", name="Asha", **extra):
    data = {"name": name, "email": email, "password": password,
            "confirm_password": password, **extra}
    return client.post("/register", data=data, follow_redirects=True)


def login(client, email="a@example.com", password="Secret123"):
    return client.post("/login", data={"email": email, "password": password},
                       follow_redirects=True)


def test_registration_works(client):
    response = register(client)
    assert b"Account created" in response.data
    user = User.query.filter_by(email="a@example.com").first()
    assert user is not None
    assert user.role == "user"
    assert user.password_hash != "Secret123"


def test_duplicate_email_prevented(client):
    register(client)
    response = register(client)
    assert b"already exists" in response.data
    assert User.query.count() == 1


def test_cannot_register_as_admin(client):
    register(client, role="admin")
    assert User.query.first().role == "user"


def test_correct_login_works(client):
    register(client)
    response = login(client)
    assert b"Energy Dashboard" in response.data
    assert b"Asha" in response.data  # name shown in the sidebar

def test_incorrect_login_rejected(client):
    register(client)
    response = login(client, password="WrongPass1")
    assert b"Invalid email or password" in response.data
    assert b"Energy Dashboard" not in response.data

def test_logout_works(client):
    register(client)
    login(client)
    response = client.post("/logout", follow_redirects=True)
    assert b"logged out" in response.data
    assert client.get("/dashboard").status_code == 302


def test_protected_page_requires_login(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_login_redirect_ignores_external_sites(client):
    register(client)
    response = client.post(
        "/login?next=//evil.example.com",
        data={"email": "a@example.com", "password": "Secret123"},
    )
    assert response.status_code == 302
    assert "evil.example.com" not in response.headers["Location"]


@pytest.fixture
def admin_route(app):
    """Adds a temporary admin-only page, so we can test the admin_required helper."""
    @app.route("/admin-only")
    @admin_required
    def admin_only():
        return "secret"
    return app


def test_admin_route_blocks_regular_user(admin_route, client):
    register(client)
    login(client)
    assert client.get("/admin-only").status_code == 403


def test_admin_route_allows_administrator(admin_route, client):
    admin = User(name="Boss", email="boss@example.com", role="admin")
    admin.set_password("Secret123")
    db.session.add(admin)
    db.session.commit()
    login(client, email="boss@example.com")
    assert client.get("/admin-only").status_code == 200