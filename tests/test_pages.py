import pytest

from app import create_app
from app.extensions import db
from app.main import PAGES
from app.models import User

DETAILS = {"display_name": "Sam", "email": "sam@example.com", "password": "long-enough-password"}


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "WTF_CSRF_ENABLED": False,
                      "RATELIMIT_ENABLED": False, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.create_all()
        yield app


def confirm(app, client):
    client.get(app.extensions["outbox"][-1]["link"])


def test_pages_need_login(app):
    client = app.test_client()
    for slug in PAGES:
        assert "/login" in client.get(f"/{slug}").headers["Location"]


def test_register_confirm_logout_login(app):
    client = app.test_client()
    client.post("/register", data=DETAILS)
    assert client.get("/dashboard").status_code == 302  # not logged in until confirmed
    confirm(app, client)
    assert client.get("/dashboard").status_code == 200
    user = db.session.scalar(db.select(User))
    assert user.password_hash != DETAILS["password"]
    client.post("/logout")
    assert client.get("/dashboard").status_code == 302
    client.post("/login", data={**DETAILS, "password": "wrong-password"})
    assert client.get("/dashboard").status_code == 302
    client.post("/login", data=DETAILS)
    assert client.get("/dashboard").status_code == 200


def test_unconfirmed_cannot_log_in(app):
    client = app.test_client()
    client.post("/register", data=DETAILS)
    client.post("/login", data=DETAILS)
    assert client.get("/dashboard").status_code == 302


def test_bad_link_is_refused(app):
    client = app.test_client()
    client.post("/register", data=DETAILS)
    link = app.extensions["outbox"][-1]["link"]
    client.get(link[:-3] + "xyz")  # a tampered link
    assert client.get("/dashboard").status_code == 302


def test_password_reset_flow(app):
    client = app.test_client()
    client.post("/register", data=DETAILS)
    confirm(app, client)
    other_device = app.test_client()
    other_device.post("/login", data=DETAILS)
    assert other_device.get("/dashboard").status_code == 200
    client.post("/logout")

    client.post("/forgot", data={"email": DETAILS["email"]})
    link = app.extensions["outbox"][-1]["link"]
    assert "/reset/" in link
    client.post(link, data={"password": "brand-new-password"})
    assert other_device.get("/dashboard").status_code == 302  # the old login ended
    client.post("/login", data={**DETAILS, "password": "brand-new-password"})
    assert client.get("/dashboard").status_code == 200

    client.post("/logout")
    client.post(link, data={"password": "someone-elses-attempt"})  # a used link
    client.post("/login", data={**DETAILS, "password": "someone-elses-attempt"})
    assert client.get("/dashboard").status_code == 302


def test_forgot_does_not_reveal_accounts(app):
    client = app.test_client()
    before = len(app.extensions.get("outbox", []))
    response = client.post("/forgot", data={"email": "nobody@example.com"})
    assert response.status_code == 302
    assert len(app.extensions.get("outbox", [])) == before


def test_privacy_page_is_public(app):
    response = app.test_client().get("/privacy")
    assert response.status_code == 200
    page = response.get_data(as_text=True).lower()
    assert "<h1>privacy</h1>" in page and "delete" in page
