import os


def database_url():
    url = os.environ.get("DATABASE_URL", "sqlite:///lumio.db")
    # Hosts give "postgresql://..."; SQLAlchemy must be told to use psycopg 3.
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = database_url()
    # Reconnect if a sleeping database has dropped the connection.
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Render sets RENDER itself: online, cookies travel over HTTPS only.
    SESSION_COOKIE_SECURE = bool(os.environ.get("RENDER"))
