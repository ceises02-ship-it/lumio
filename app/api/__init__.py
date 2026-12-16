from datetime import date, time

from flask import Blueprint, abort, request
from flask_login import current_user
from sqlalchemy.orm.exc import StaleDataError
from werkzeug.exceptions import HTTPException

from ..extensions import db
from ..models import Assignment, Event, Subject, utcnow

bp = Blueprint("api", __name__)


@bp.before_request
def require_login():
    if request.endpoint != "api.health" and not current_user.is_authenticated:
        abort(401, "Please log in again.")


@bp.errorhandler(HTTPException)
def json_error(error):
    return {"error": error.description}, error.code


@bp.errorhandler(StaleDataError)
def stale(_):
    db.session.rollback()
    return {"error": "This changed somewhere else. Reload the page."}, 409


@bp.get("/health")
def health():
    return {"status": "ok"}


def mine(model):
    """Only the logged-in student's records that are not deleted."""
    return db.select(model).filter_by(user_id=current_user.id, deleted_at=None)


def get_mine(model, record_id):
    record = db.session.scalar(mine(model).filter_by(id=record_id))
    if record is None:
        abort(404, "Not found.")
    return record


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Invalid request.")
    return data


def text(data, key, limit, required=True):
    value = str(data.get(key) or "").strip()
    if (required and not value) or len(value) > limit:
        abort(400, f"{key.title()} must be 1 to {limit} characters.")
    return value


def check_version(record, data):
    if data.get("version") != record.version:
        abort(409, "This changed somewhere else. Reload the page.")


@bp.get("/subjects")
def list_subjects():
    rows = db.session.scalars(mine(Subject).order_by(Subject.name))
    return [{"id": s.id, "name": s.name, "version": s.version} for s in rows]


@bp.post("/subjects")
def add_subject():
    subject = Subject(user_id=current_user.id, name=text(body(), "name", 80))
    db.session.add(subject)
    db.session.commit()
    return {"id": subject.id}, 201


def as_json(a):
    return {"id": a.id, "version": a.version, "title": a.title,
            "description": a.description, "subject_id": a.subject_id,
            "due_date": a.due_date.isoformat(), "priority": a.priority,
            "completed": a.completed_at is not None}


def fill(a, data):
    a.title = text(data, "title", 120)
    a.description = text(data, "description", 2000, required=False)
    try:
        a.due_date = date.fromisoformat(str(data.get("due_date")))
    except ValueError:
        abort(400, "Choose a due date.")
    if data.get("priority") not in ("low", "medium", "high"):
        abort(400, "Choose a priority.")
    a.priority = data["priority"]
    subject_id = data.get("subject_id") or None
    if subject_id:
        get_mine(Subject, subject_id)  # must belong to this student
    a.subject_id = subject_id
    done = data.get("completed") is True
    a.completed_at = (a.completed_at or utcnow()) if done else None


@bp.get("/assignments")
def list_assignments():
    rows = db.session.scalars(mine(Assignment).order_by(Assignment.due_date))
    return [as_json(a) for a in rows]


@bp.post("/assignments")
def add_assignment():
    a = Assignment(user_id=current_user.id)
    fill(a, body())
    db.session.add(a)
    db.session.commit()
    return as_json(a), 201


@bp.route("/assignments/<record_id>", methods=["PUT", "DELETE"])
def change_assignment(record_id):
    a, data = get_mine(Assignment, record_id), body()
    check_version(a, data)
    if request.method == "DELETE":
        a.soft_delete()
    else:
        fill(a, data)
    db.session.commit()
    return as_json(a)


def event_json(e):
    def clock(value):
        return value.strftime("%H:%M") if value else ""

    return {"id": e.id, "version": e.version, "title": e.title, "type": e.type,
            "subject_id": e.subject_id, "day": e.day.isoformat(),
            "start_time": clock(e.start_time), "end_time": clock(e.end_time)}


def fill_event(e, data):
    e.title = text(data, "title", 120)
    if data.get("type") not in ("exam", "class", "study", "other"):
        abort(400, "Choose a type.")
    e.type = data["type"]
    try:
        e.day = date.fromisoformat(str(data.get("day")))
        start, end = (time.fromisoformat(data[k]) if data.get(k) else None
                      for k in ("start_time", "end_time"))
    except (ValueError, TypeError):
        abort(400, "Check the date and times.")
    if end and (not start or end <= start):
        abort(400, "The end time must be after the start time.")
    e.start_time, e.end_time = start, end
    subject_id = data.get("subject_id") or None
    if subject_id:
        get_mine(Subject, subject_id)
    e.subject_id = subject_id


@bp.get("/events")
def list_events():
    rows = db.session.scalars(mine(Event).order_by(Event.day, Event.start_time))
    return [event_json(e) for e in rows]


@bp.post("/events")
def add_event():
    e = Event(user_id=current_user.id)
    fill_event(e, body())
    db.session.add(e)
    db.session.commit()
    return event_json(e), 201


@bp.route("/events/<record_id>", methods=["PUT", "DELETE"])
def change_event(record_id):
    e, data = get_mine(Event, record_id), body()
    check_version(e, data)
    if request.method == "DELETE":
        e.soft_delete()
    else:
        fill_event(e, data)
    db.session.commit()
    return event_json(e)
