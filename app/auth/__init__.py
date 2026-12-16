from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..extensions import db, limiter
from ..models import User
from .forms import LoginForm, RegisterForm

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
            login_user(user)
            return dashboard()
        flash("Email or password is incorrect.")  # never say which one
    return render_template("auth.html", form=form, title="Log in")


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.landing"))
