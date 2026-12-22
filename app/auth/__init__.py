import json

from itsdangerous import BadSignature, URLSafeTimedSerializer

from flask import Blueprint, current_app, Response, flash, redirect, render_template, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..extensions import db, limiter
from ..models import utcnow
from .mail import send_email
from ..main import PAGES
from ..models import Assignment, Event, Goal, Note, Reminder, StudySession, Subject, User
from .forms import DeleteForm, LoginForm, ForgotForm, PasswordForm, ProfileForm, RegisterForm, ResendForm, ResetForm

bp = Blueprint("auth", __name__)


def dashboard():
    return redirect(url_for("main.page", slug="dashboard"))


def serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="verify-email")


def send_verification(user):
    token = serializer().dumps({"id": user.id, "email": user.email})
    link = url_for("auth.verify", token=token, _external=True)
    body = (f"Hi {user.display_name},\n\nConfirm your email to start using Lumio:\n{link}\n\n"
            "The link works for 24 hours. If you did not sign up, ignore this email.")
    try:
        send_email(user.email, "Confirm your Lumio account", body, link)
    except Exception:  # a failed email must not crash sign-up
        current_app.logger.exception("Could not send verification email")
        flash("We could not send the email just now. Please try again shortly.")


def reset_serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="reset-password")


def send_reset(user):
    # The password fingerprint makes the link work once: it stops matching after a change.
    token = reset_serializer().dumps({"id": user.id, "pf": user.fingerprint()})
    link = url_for("auth.reset", token=token, _external=True)
    body = (f"Hi {user.display_name},\n\nChoose a new Lumio password here:\n{link}\n\n"
            "The link works once and for 1 hour. If you did not ask for this, ignore this email.")
    send_email(user.email, "Reset your Lumio password", body, link)


def notify_password_changed(user):
    body = (f"Hi {user.display_name},\n\nYour Lumio password was just changed. If that was you, "
            "there is nothing to do.\nIf it was not you, reset it straight away: "
            f"{url_for('auth.forgot', _external=True)}\n")
    try:
        send_email(user.email, "Your Lumio password was changed", body)
    except Exception:
        current_app.logger.exception("Could not send the password notice")


def user_from_reset_token(token):
    try:
        data = reset_serializer().loads(token, max_age=60 * 60)
    except BadSignature:  # includes expired links
        return None
    user = db.session.get(User, data["id"])
    return user if user and user.fingerprint() == data["pf"] else None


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
            send_verification(user)
            return redirect(url_for("auth.check_email"))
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
            if not user.is_verified:
                flash("Please confirm your email first. You can get a new link here.")
                return redirect(url_for("auth.check_email"))
            login_user(user, remember=form.remember.data)
            return dashboard()
        flash("Email or password is incorrect.")  # never say which one
    return render_template("auth.html", form=form, title="Log in")


@bp.route("/forgot", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def forgot():
    form = ForgotForm()
    if form.validate_on_submit():
        user = find_user(form.email.data)
        if user:
            try:
                send_reset(user)
            except Exception:
                current_app.logger.exception("Could not send the reset email")
        # The same answer whether or not the account exists.
        flash("If that email has an account, we have sent a reset link.")
        return redirect(url_for("auth.forgot"))
    return render_template("simple_form.html", form=form, title="Forgot your password?",
                           text="Enter your email and we will send you a link to choose a new password.")


@bp.route("/reset/<token>", methods=["GET", "POST"])
@limiter.limit("10 per hour", methods=["POST"])
def reset(token):
    user = user_from_reset_token(token)
    if not user:
        flash("That link is invalid, already used, or has expired. Ask for a new one.")
        return redirect(url_for("auth.forgot"))
    form = ResetForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        if not user.email_verified_at:  # they proved they own the inbox
            user.email_verified_at = utcnow()
        db.session.commit()
        notify_password_changed(user)
        flash("Password changed. You can log in now.")
        return redirect(url_for("auth.login"))
    return render_template("simple_form.html", form=form, title="Choose a new password", text="")


@bp.get("/check-email")
def check_email():
    return render_template("check_email.html", form=ResendForm())


@bp.post("/resend")
@limiter.limit("3 per hour")
def resend():
    form = ResendForm()
    if form.validate_on_submit():
        user = find_user(form.email.data)
        if user and not user.is_verified:
            send_verification(user)
    # The same answer whether or not the account exists.
    flash("If that account needs confirming, we have sent a new link.")
    return redirect(url_for("auth.check_email"))


@bp.get("/verify/<token>")
def verify(token):
    try:
        data = serializer().loads(token, max_age=24 * 60 * 60)
    except BadSignature:  # includes expired links
        flash("That link is invalid or has expired. Get a new one below.")
        return redirect(url_for("auth.check_email"))
    user = db.session.get(User, data["id"])
    if not user or user.email != data["email"]:
        return redirect(url_for("auth.check_email"))
    if not user.email_verified_at:
        user.email_verified_at = utcnow()
        db.session.commit()
    login_user(user)
    return dashboard()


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
        user = db.session.get(User, current_user.id)
        user.set_password(form.new.data)
        db.session.commit()
        login_user(user)  # keeps this device logged in; every other device is logged out
        notify_password_changed(user)
        flash("Password changed. Other devices have been logged out.")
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
