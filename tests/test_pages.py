import pytest

from app import create_app
from app.extensions import db
from app.main import PAGES
from app.models import User


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "WTF_CSRF_ENABLED": False,
                      "RATELIMIT_ENABLED": False, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.create_all()
        yield app.test_client()


def test_pages_need_login(client):
    for slug in PAGES:
        assert "/login" in client.get(f"/{slug}").headers["Location"]


def test_register_logout_login(client):
    details = {"display_name": "Sam", "email": "sam@example.com", "password": "long-enough-password"}
    client.post("/register", data=details)
    user = db.session.scalar(db.select(User))
    assert user.password_hash != details["password"]
    assert client.get("/dashboard").status_code == 200
    client.post("/logout")
    assert client.get("/dashboard").status_code == 302
    client.post("/login", data={**details, "password": "wrong-password"})
    assert client.get("/dashboard").status_code == 302
    client.post("/login", data=details)
    assert client.get("/dashboard").status_code == 200
