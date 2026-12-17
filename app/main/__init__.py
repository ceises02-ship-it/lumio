from flask import Blueprint, abort, render_template
from flask_login import login_required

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
    return render_template("landing.html")


@bp.get("/<slug>")
@login_required
def page(slug):
    if slug not in PAGES:
        abort(404)
    title, phase = PAGES[slug]
    template = f"{slug}.html" if slug in ("dashboard", "assignments", "calendar", "timer", "notes", "study-smarter", "progress", "reminders") else "page.html"
    return render_template(template, pages=PAGES, slug=slug,
                           title=title, phase=phase)
