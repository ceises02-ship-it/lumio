import uuid
from datetime import date, datetime, time, timezone

from flask import Blueprint, abort, request
from flask_login import current_user
from sqlalchemy import or_
from sqlalchemy.orm.exc import StaleDataError
from werkzeug.exceptions import HTTPException

from ..extensions import db
from ..models import Assignment, Event, Goal, Note, Reminder, StudySession, Subject, utcnow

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


@bp.route("/subjects/<record_id>", methods=["PUT", "DELETE"])
def change_subject(record_id):
    s, data = get_mine(Subject, record_id), body()
    check_version(s, data)
    if request.method == "DELETE":
        s.soft_delete()
        # Keep the student's work; it just loses its subject label.
        for model in (Assignment, Event, Note, StudySession):
            db.session.execute(db.update(model).where(
                model.user_id == current_user.id, model.subject_id == s.id).values(subject_id=None))
    else:
        s.name = text(data, "name", 80)
    db.session.commit()
    return {"id": s.id, "name": s.name, "version": s.version}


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


def session_json(s):
    # SQLite drops the time zone, so add UTC back before sending.
    ended = s.ended_at if s.ended_at.tzinfo else s.ended_at.replace(tzinfo=timezone.utc)
    return {"id": s.id, "subject_id": s.subject_id, "ended_at": ended.isoformat(),
            "focused_seconds": s.focused_seconds}


@bp.get("/sessions")
def list_sessions():
    rows = db.session.scalars(mine(StudySession).order_by(StudySession.ended_at.desc()))
    return [session_json(s) for s in rows]


@bp.post("/sessions")
def add_session():
    data = body()
    try:
        session_id = str(uuid.UUID(str(data.get("id"))))
        started, ended = (datetime.fromisoformat(str(data.get(k))).astimezone(timezone.utc)
                          for k in ("started_at", "ended_at"))
        seconds = int(data.get("focused_seconds"))
    except (ValueError, TypeError):
        abort(400, "Invalid session.")
    if not (0 < seconds <= 4 * 60 * 60 and seconds <= (ended - started).total_seconds() + 5):
        abort(400, "Invalid study time.")
    existing = db.session.get(StudySession, session_id)
    if existing:  # a retry of a save that already arrived
        if existing.user_id != current_user.id:
            abort(409, "Could not save this session.")
        return session_json(existing)
    subject_id = data.get("subject_id") or None
    if subject_id:
        get_mine(Subject, subject_id)
    s = StudySession(id=session_id, user_id=current_user.id, subject_id=subject_id,
                     started_at=started, ended_at=ended, focused_seconds=seconds)
    db.session.add(s)
    db.session.commit()
    return session_json(s), 201


def note_json(n):
    return {"id": n.id, "version": n.version, "title": n.title, "body": n.body,
            "month": n.month, "subject_id": n.subject_id}


def fill_note(n, data):
    n.title = text(data, "title", 120)
    n.body = text(data, "body", 20000, required=False)
    try:
        n.month = date.fromisoformat(f"{data.get('month')}-01").strftime("%Y-%m")
    except ValueError:
        abort(400, "Choose a month.")
    subject_id = data.get("subject_id") or None
    if subject_id:
        get_mine(Subject, subject_id)
    n.subject_id = subject_id


@bp.get("/notes")
def list_notes():
    rows = db.session.scalars(mine(Note).order_by(Note.updated_at.desc()))
    return [note_json(n) for n in rows]


@bp.post("/notes")
def add_note():
    n = Note(user_id=current_user.id)
    fill_note(n, body())
    db.session.add(n)
    db.session.commit()
    return note_json(n), 201


@bp.route("/notes/<record_id>", methods=["PUT", "DELETE"])
def change_note(record_id):
    n, data = get_mine(Note, record_id), body()
    check_version(n, data)
    if request.method == "DELETE":
        n.soft_delete()
    else:
        fill_note(n, data)
    db.session.commit()
    return note_json(n)


@bp.route("/goal", methods=["GET", "PUT"])
def goal():
    record = db.session.scalar(mine(Goal))
    if request.method == "PUT":
        try:
            minutes = int(body().get("target_minutes"))
        except (ValueError, TypeError):
            abort(400, "Enter a number of hours.")
        if not 30 <= minutes <= 6000:
            abort(400, "Choose between 0.5 and 100 hours.")
        record = record or Goal(user_id=current_user.id)
        record.target_minutes = minutes
        db.session.add(record)
        db.session.commit()
    return {"target_minutes": record.target_minutes if record else None}


def reminder_json(r):
    return {"id": r.id, "version": r.version, "title": r.title,
            "remind_at": r.remind_at.strftime("%Y-%m-%dT%H:%M")}


@bp.get("/reminders")
def list_reminders():
    rows = db.session.scalars(mine(Reminder).filter_by(dismissed_at=None).order_by(Reminder.remind_at))
    return [reminder_json(r) for r in rows]


@bp.post("/reminders")
def add_reminder():
    data = body()
    try:
        when = datetime.fromisoformat(str(data.get("remind_at"))).replace(tzinfo=None)
    except ValueError:
        abort(400, "Choose a date and time.")
    r = Reminder(user_id=current_user.id, title=text(data, "title", 120), remind_at=when)
    db.session.add(r)
    db.session.commit()
    return reminder_json(r), 201


@bp.delete("/reminders/<record_id>")
def dismiss_reminder(record_id):
    r, data = get_mine(Reminder, record_id), body()
    check_version(r, data)
    r.dismissed_at = utcnow()
    db.session.commit()
    return reminder_json(r)


@bp.get("/search")
def search():
    q = request.args.get("q", "").strip()[:50]
    if len(q) < 2:
        return []
    safe = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    like = f"%{safe}%"
    plan = ((Assignment, "Assignment", "assignments", [Assignment.title]),
            (Event, "Event", "calendar", [Event.title]),
            (Note, "Note", "notes", [Note.title, Note.body]))
    found = []
    for model, kind, slug, columns in plan:
        condition = or_(*[c.ilike(like, escape="\\") for c in columns])
        for row in db.session.scalars(mine(model).where(condition).limit(5)):
            found.append({"kind": kind, "title": row.title, "url": f"/{slug}"})
    return found
