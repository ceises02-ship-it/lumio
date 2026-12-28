# How Lumio works

Study notes for explaining the project.

## 1. The big picture

A student's browser loads a page from Flask. JavaScript on that page then talks to Flask's JSON API to read and save data. Flask checks who is asking, talks to the database through SQLAlchemy, and answers with JSON.

```
Browser (HTML, CSS, JavaScript)
   |  HTTPS, session cookie, CSRF token
   v
Flask (routes -> checks -> SQLAlchemy)
   v
SQLite (on a laptop) / PostgreSQL on Neon (live)
```

## 2. What happens when you add an assignment

1. You press Save. `assignments.js` sends the data to `/api/assignments`.
2. `api.js` adds a CSRF token to the request.
3. Flask checks that you are logged in, and the input is valid (title length, date, priority).
4. SQLAlchemy saves a row that belongs to you.
5. Flask answers with JSON, and the page redraws the list.

## 3. Keeping students' data apart

Every query goes through one helper, `mine()` in `app/api/__init__.py`. It adds `user_id = current user` and `deleted_at is empty`. A test creates two students and checks that one cannot read or delete the other's records.

## 4. The database

Tables: user, subject, assignment, event, note, study_session, goal, reminder.

Records a student creates share a base (`SyncMixin`):

- a UUID as the id, so a record can be created on a device without clashing,
- a `version` number, which Flask uses to refuse an edit made on stale data,
- `deleted_at`, so a deleted item stays as a hidden row. This is a soft delete.

Deleting a whole account is a hard delete: every row is erased.

A migration is a recorded change to the database design. Render applies them on each deploy.

## 5. Accounts and sessions

- **Passwords:** hashed with Argon2, so the real password is never stored.
- **Login:** Flask-Login keeps a signed session cookie. The user id in it includes a fingerprint of the password hash, so changing the password ends every older login.
- **Email confirmation:** a signed link (itsdangerous) that works for 24 hours.
- **Password reset:** a signed link that works for 1 hour and once, because it also carries the password fingerprint.
- **Rate limits:** sign-in 5 a minute, sign-up 10 an hour, reset 5 an hour.

## 6. Attacks and how Lumio defends

| Attack | Defence |
| --- | --- |
| Stealing data from another student | Every query filtered by the current user |
| Cross-site scripting (injected script) | Text inserted as text, never HTML; Content Security Policy |
| Cross-site request forgery | CSRF token on every change |
| Password guessing | Argon2, rate limits, wrong-login message never says which part was wrong |
| Fake or borrowed email | Confirmation link before the account works |
| Clickjacking | `frame-ancestors 'none'` |

## 7. The timer

The timer stores an end time and works out what is left from the clock. Counting seconds in the page is not reliable, because browsers slow down background tabs. The state lives in the browser, so a refresh does not lose it. A finished session is sent with a UUID, so a retry never saves it twice.

## 8. Installable app and offline page

A manifest and a service worker let a phone install Lumio. The service worker keeps design files for speed and shows an offline page. It never stores private pages or data.

## 9. Deployment

- Code on GitHub. Pushing to `main` makes Render rebuild.
- Build: install libraries, then `flask --app run db upgrade`.
- Start: `gunicorn --workers 1 --threads 4 "app:create_app()"`.
- Database on Neon. Email through Brevo's web API, because free Render services block SMTP.
- UptimeRobot checks the site and emails me if it is down.

## 10. Testing

`pytest` runs 19 tests against an in-memory database: accounts, email links, password reset, privacy between students, the API, security headers and the pages. Tests do not cover how pages look in a browser, so those I checked by hand.

## 11. Questions to practise

- Why Flask and plain JavaScript? *They are small enough to understand completely.*
- Why hash passwords, and why Argon2? *So a leaked database does not reveal passwords; Argon2 is slow on purpose.*
- What stops a student from reading someone else's notes? *`mine()` filters every query, and a test checks it.*
- What is CSRF? *A trick where another site makes your browser send a request; the token proves the request came from Lumio.*
- Why soft delete? *Later, other devices must learn what was deleted.*
- What is a migration? *A recorded change to the database design.*
- What would you improve first? *Offline editing, then push reminders and profile photos.*
