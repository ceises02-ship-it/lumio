import pytest

from app import create_app
from app.extensions import db


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "WTF_CSRF_ENABLED": False,
                      "RATELIMIT_ENABLED": False, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.create_all()
    return app


def student(app, email):
    client = app.test_client()
    client.post("/register", data={"display_name": "S", "email": email,
                                   "password": "long-enough-password"})
    return client


def test_create_edit_and_privacy(app):
    a = student(app, "a@example.com")
    new = {"title": "Essay", "due_date": "2027-02-01", "priority": "high"}
    item = a.post("/api/assignments", json=new).get_json()
    url = f"/api/assignments/{item['id']}"
    assert a.put(url, json={**item, "completed": True}).status_code == 200
    assert a.put(url, json=item).status_code == 409  # old version
    b = student(app, "b@example.com")
    assert b.get("/api/assignments").get_json() == []
    assert b.delete(url, json=item).status_code == 404
