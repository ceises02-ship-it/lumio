# Lumio

Learn. Focus. Grow.

## Run it
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env             # Windows: copy .env.example .env
    python run.py                    # open http://127.0.0.1:5000
    python -m pytest

Make a SECRET_KEY with: python -c "import secrets; print(secrets.token_hex(32))"

## What each file does
| File | Job |
| --- | --- |
| run.py | Starts the development server |
| app/__init__.py | App factory: builds the app, so tests can build their own copy |
| app/config.py | Settings read from the environment |
| app/extensions.py | Database, migrations, CSRF; kept apart to avoid circular imports |
| app/main/ | Routes that return pages |
| app/api/ | Routes that return JSON |
| app/models/base.py | UUID, version, updated_at, deleted_at for synced records |
| app/templates/ | Page layout and landing page placeholder |
| app/static/css/tokens.css | Colours, including a first dark set |
| app/static/js/api.js | Sends requests with the CSRF token |
| tests/ | Checks the pages and the conflict detection |

## Notes
- SQLite does not keep time zones: treat every stored time as UTC.
- A stale write on the server raises StaleDataError. The API must also compare
  the version the device sends (added with the first editable record).

## Next
Phase 2: design system and navigation. Phase 3: accounts and first migration.
