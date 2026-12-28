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
    client.get(app.extensions["outbox"][-1]["link"])  # click the email link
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


def test_events(app):
    client = student(app, "c@example.com")
    exam = {"title": "Exam", "type": "exam", "day": "2027-06-01", "start_time": "09:00"}
    assert client.post("/api/events", json=exam).status_code == 201
    assert client.post("/api/events", json={**exam, "end_time": "08:00"}).status_code == 400
    assert len(client.get("/api/events").get_json()) == 1


def test_session_saved_once(app):
    client = student(app, "d@example.com")
    session = {"id": "12345678-1234-4234-8234-123456789abc", "focused_seconds": 600,
               "started_at": "2027-01-01T08:00:00Z", "ended_at": "2027-01-01T08:10:00Z"}
    assert client.post("/api/sessions", json=session).status_code == 201
    assert client.post("/api/sessions", json=session).status_code == 200  # retry
    assert len(client.get("/api/sessions").get_json()) == 1


def test_notes_are_private(app):
    a = student(app, "e@example.com")
    note = {"title": "Week 1", "body": "Hello", "month": "2027-02"}
    assert a.post("/api/notes", json=note).status_code == 201
    assert student(app, "f@example.com").get("/api/notes").get_json() == []


def test_goal_and_reminder(app):
    client = student(app, "g@example.com")
    assert client.put("/api/goal", json={"target_minutes": 600}).get_json()["target_minutes"] == 600
    new = {"title": "Revise", "remind_at": "2027-03-01T10:00"}
    item = client.post("/api/reminders", json=new).get_json()
    client.delete(f"/api/reminders/{item['id']}", json=item)
    assert client.get("/api/reminders").get_json() == []


def test_password_export_delete(app):
    client = student(app, "h@example.com")
    client.post("/api/subjects", json={"name": "Maths"})
    assert client.get("/settings").status_code == 200
    assert "Maths" in client.get("/settings/export").get_data(as_text=True)
    client.post("/settings/password", data={"current": "long-enough-password", "new": "another-long-one"})
    client.post("/settings/delete", data={"password": "wrong-password"})
    assert client.get("/dashboard").status_code == 200
    client.post("/settings/delete", data={"password": "another-long-one"})
    assert client.get("/dashboard").status_code == 302


def test_install_files(app):
    client = app.test_client()
    for url in ("/sw.js", "/offline", "/static/manifest.webmanifest", "/static/icons/icon-192.png"):
        assert client.get(url).status_code == 200


def test_search_and_profile(app):
    client = student(app, "s@example.com")
    client.post("/api/notes", json={"title": "Networks", "body": "tcp", "month": "2027-01"})
    found = client.get("/api/search?q=netw").get_json()
    assert found[0]["kind"] == "Note"
    assert student(app, "t@example.com").get("/api/search?q=netw").get_json() == []
    client.post("/settings/profile", data={"display_name": "Charlene"})
    assert "Charlene" in client.get("/settings").get_data(as_text=True)


def test_security_headers(app):
    headers = app.test_client().get("/login").headers
    assert "script-src 'self'" in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_rename_and_delete_subject(app):
    client = student(app, "u@example.com")
    subject = client.get("/api/subjects").get_json()
    client.post("/api/subjects", json={"name": "Maths"})
    subject = client.get("/api/subjects").get_json()[0]
    assert client.put(f"/api/subjects/{subject['id']}", json={**subject, "name": "Math"}).get_json()["name"] == "Math"
    item = client.post("/api/assignments", json={"title": "HW", "due_date": "2027-02-01",
                                                   "priority": "low", "subject_id": subject["id"]}).get_json()
    fresh = client.get("/api/subjects").get_json()[0]
    assert client.delete(f"/api/subjects/{subject['id']}", json=fresh).status_code == 200
    assert client.get("/api/subjects").get_json() == []
    assert client.get("/api/assignments").get_json()[0]["subject_id"] is None
