from flask import Blueprint, abort, current_app, redirect, render_template, url_for
from flask_login import current_user, login_required

bp = Blueprint("main", __name__)

# One list drives the sidebar and the routes: slug -> (label, roadmap phase)
PAGES = {
    "dashboard": ("Dashboard", 4),
    "calendar": ("My Calendar", 5),
    "assignments": ("Assignments", 5),
    "timer": ("Study Timer", 6),
    "notes": ("My Notes", 7),
    "study-smarter": ("Study Smarter", 7),
    "progress": ("My Progress", 8),
    "reminders": ("Reminders", 8),
    "settings": ("Settings", 3),
}


@bp.get("/")
def landing():
    if current_user.is_authenticated:
        return redirect(url_for("main.page", slug="dashboard"))
    # Visitors land straight on the login page; landing.html is kept for later.
    return redirect(url_for("auth.login"))


# The service worker must be served from the root to cover the whole site.
@bp.get("/sw.js")
def service_worker():
    response = current_app.send_static_file("sw.js")
    response.headers["Cache-Control"] = "no-cache"
    return response


@bp.get("/offline")
def offline():
    return render_template("offline.html")


@bp.get("/privacy")
def privacy():
    return render_template("privacy.html", contact=current_app.config.get("MAIL_SENDER"))


@bp.get("/<slug>")
@login_required
def page(slug):
    if slug not in PAGES:
        abort(404)
    title, phase = PAGES[slug]
    template = f"{slug}.html" if slug in ("dashboard", "assignments", "calendar", "timer", "notes", "study-smarter", "progress", "reminders") else "page.html"
    return render_template(template, pages=PAGES, slug=slug,
                           title=title, phase=phase)
