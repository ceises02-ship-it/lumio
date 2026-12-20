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
    # Replace old connections instead of testing one before every request.
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_recycle": 240}
    # Email sending (see the Brevo steps). Without MAIL_SERVER the link is printed instead.
    MAIL_SERVER = os.environ.get("MAIL_SERVER")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
    MAIL_SENDER = os.environ.get("MAIL_SENDER")
    BREVO_API_KEY = os.environ.get("BREVO_API_KEY")  # used instead of SMTP when set
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = bool(os.environ.get("RENDER"))
    REMEMBER_COOKIE_DURATION = 60 * 60 * 24 * 30  # 30 days, in seconds
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    REMEMBER_COOKIE_SAMESITE = "Lax"
