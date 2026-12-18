import pytest
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app import create_app
from app.extensions import db
from app.models import SyncMixin


class Sample(SyncMixin, db.Model):  # test-only table
    title = db.Column(db.String(80))


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "test",
                      "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.create_all()
        yield app


def test_pages_respond(app):
    client = app.test_client()
    assert client.get("/", follow_redirects=True).status_code == 200
    assert client.get("/api/health").get_json() == {"status": "ok"}


def test_stale_edit_is_rejected(app):
    item = Sample(title="first")
    db.session.add(item)
    db.session.commit()
    with Session(db.engine) as other_device:
        stale = other_device.get(Sample, item.id)
        item.title = "laptop edit"
        db.session.commit()
        stale.title = "phone edit"
        with pytest.raises(StaleDataError):
            other_device.commit()
