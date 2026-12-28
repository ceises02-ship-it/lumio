# Lumio

**Learn. Focus. Grow.**

Lumio is a study planner for university and college students. It brings assignments, exams, study time, notes and progress into one place, so a student always knows what to do next.

**Live demo:** https://lumio-bbx3.onrender.com
The demo runs on a free plan, so the first visit after a quiet spell can take about a minute to wake up.

![Login page](docs/screenshots/login.png)
![Dashboard](docs/screenshots/dashboard.png)

## Features

- **Dashboard:** upcoming deadlines, next exam countdown, today's schedule, a calendar overview and an assignment progress ring, all calculated from the student's own data.
- **Assignments:** subjects, priorities, due dates, search and filters, complete and reopen.
- **Calendar:** exams, classes and study sessions, with assignment deadlines shown on it.
- **Study timer:** focus and break sessions that keep accurate time, with a plant that grows while you focus. Sessions are saved to your history.
- **Notes:** organised by subject and month, with search.
- **Progress:** weekly goal ring, 7-day chart and study streak.
- **Reminders and notifications:** a bell showing due reminders, near deadlines and exams.
- **Study Smarter:** six study methods explained step by step.
- **Accounts:** email confirmation, password reset, profile editing, data download and account deletion.
- **Search** across assignments, events and notes.
- **Light and dark themes**, installable on a phone as a web app.

![Assignments](docs/screenshots/assignments.png)
![Calendar](docs/screenshots/calendar.png)
![Study timer](docs/screenshots/timer.png)

## Tech stack

| Part | Technology |
| --- | --- |
| Frontend | HTML, CSS, plain JavaScript (no framework) |
| Backend | Python 3.14, Flask |
| Database | SQLite for development, PostgreSQL (Neon) in production, via SQLAlchemy and Flask-Migrate |
| Accounts | Flask-Login, Flask-WTF (CSRF), Argon2 password hashing, Flask-Limiter |
| Email | Brevo (HTTP API) |
| Hosting | Render (web service), Neon (database), UptimeRobot (uptime check) |
| Tests | pytest |

## Security

- Passwords are hashed with Argon2. Every query is limited to the logged-in student, and a test checks that one student cannot see another's data.
- Forms are protected against cross-site request forgery. User text is shown as text, never run as code.
- A Content Security Policy and other security headers are sent with every response.
- Sign-in, sign-up and password reset are rate limited.
- New accounts must confirm their email. Reset links work once and for one hour. Changing a password logs out other devices.
- Lumio has not had a professional security audit. See `docs/HOW_IT_WORKS.md` for how each protection works.

## Run it on your own computer

You need Python 3.12 or newer and Git.

```
git clone https://github.com/ceises02-ship-it/lumio.git
cd lumio
python -m venv .venv
.venv\Scripts\activate          # Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Mac or Linux: cp .env.example .env
```

Open `.env` and set `SECRET_KEY` to a long random value. You can make one with:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

Then create the database and start the app:

```
flask --app run db upgrade
python run.py
```

Open http://127.0.0.1:5000. Without email settings, confirmation and reset links are printed in the terminal instead of being emailed.

Run the tests with `python -m pytest`.

## Settings (environment variables)

| Name | Purpose |
| --- | --- |
| `SECRET_KEY` | Signs sessions and email links. Required. |
| `DATABASE_URL` | Database address. Defaults to a local SQLite file. |
| `BREVO_API_KEY` | Sends email through Brevo's web API. |
| `MAIL_SENDER` | The verified sender address for emails. |

Never commit your `.env` file.

## Project layout

```
app/
  auth/        sign-up, login, email confirmation, password reset, settings
  api/         JSON API for assignments, events, notes, sessions, search
  main/        page routes, landing and privacy pages
  models/      database tables
  templates/   HTML pages
  static/      CSS, JavaScript, icons, service worker
migrations/    database change history
tests/         automated tests
docs/          project notes and screenshots
```

## Known limits

- No offline editing yet. The installed app shows an offline page, and saved design files load quickly, but data needs a connection.
- Reminders only appear while Lumio is open. Push notifications are not built.
- No profile photo upload.
- On the free hosting plans, the app sleeps when idle, and the database keeps a 6 hour restore window plus one manual snapshot.

## Roadmap

Weekly calendar view, repeating events, offline editing with sync, profile photos, push reminders.

## Built by

Charlene Eises, student of Computer Science and Informatics. This project was built with AI assistance (Claude). I reviewed, tested and can explain each part, and `docs/HOW_IT_WORKS.md` is my own study guide to it.
