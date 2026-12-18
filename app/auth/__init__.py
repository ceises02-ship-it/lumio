import json

from flask import Blueprint, Response, flash, redirect, render_template, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..extensions import db, limiter
from ..main import PAGES
from ..models import Assignment, Event, Goal, Note, Reminder, StudySession, Subject, User
from .forms import DeleteForm, LoginForm, PasswordForm, ProfileForm, RegisterForm

bp = Blueprint("auth", __name__)


def dashboard():
    return redirect(url_for("main.page", slug="dashboard"))


def find_user(email):
    return db.session.scalar(db.select(User).filter_by(email=email))


@bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per hour", methods=["POST"])
def register():
    if current_user.is_authenticated:
        return dashboard()
    form = RegisterForm()
    if form.validate_on_submit():
        if find_user(form.email.data):
            flash("That email already has an account. Log in instead.")
        else:
            user = User(email=form.email.data, display_name=form.display_name.data.strip())
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            return dashboard()
    return render_template("auth.html", form=form, title="Create account")


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return dashboard()
    form = LoginForm()
    if form.validate_on_submit():
        user = find_user(form.email.data)
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            return dashboard()
        flash("Email or password is incorrect.")  # never say which one
    return render_template("auth.html", form=form, title="Log in")


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.landing"))


OWNED = (Assignment, Event, Note, StudySession, Reminder, Goal, Subject)  # Subject last


@bp.get("/settings")
@login_required
def settings():
    return render_template("settings.html", pages=PAGES, slug="settings", title="Settings",
                           profile_form=ProfileForm(display_name=current_user.display_name),
                           password_form=PasswordForm(), delete_form=DeleteForm())


@bp.post("/settings/profile")
@login_required
def change_profile():
    form = ProfileForm()
    if form.validate_on_submit() and form.display_name.data.strip():
        current_user.display_name = form.display_name.data.strip()
        db.session.commit()
        flash("Profile saved.")
    else:
        flash("Profile not saved. Enter a name of up to 80 characters.")
    return redirect(url_for("auth.settings") + "#profile")


@bp.post("/settings/password")
@login_required
@limiter.limit("5 per minute")
def change_password():
    form = PasswordForm()
    if form.validate_on_submit() and current_user.check_password(form.current.data):
        current_user.set_password(form.new.data)
        db.session.commit()
        flash("Password changed.")
    else:
        flash("Password not changed. Check your current password and use 10+ characters.")
    return redirect(url_for("auth.settings"))


@bp.get("/settings/export")
@login_required
def export():
    data = {"name": current_user.display_name, "email": current_user.email}
    for model in OWNED:
        rows = db.session.scalars(db.select(model).filter_by(user_id=current_user.id, deleted_at=None))
        data[model.__tablename__] = [
            {c.name: getattr(r, c.name) for c in model.__table__.columns if c.name != "user_id"}
            for r in rows]
    return Response(json.dumps(data, default=str, indent=2), mimetype="application/json",
                    headers={"Content-Disposition": "attachment; filename=lumio-data.json"})


@bp.post("/settings/delete")
@login_required
@limiter.limit("5 per minute")
def delete_account():
    form = DeleteForm()
    if not (form.validate_on_submit() and current_user.check_password(form.password.data)):
        flash("Account not deleted: the password was incorrect.")
        return redirect(url_for("auth.settings"))
    user = db.session.get(User, current_user.id)
    for model in OWNED:
        db.session.execute(db.delete(model).where(model.user_id == user.id))
    logout_user()
    db.session.delete(user)
    db.session.commit()
    return redirect(url_for("main.landing"))
