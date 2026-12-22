import hmac

from dotenv import load_dotenv
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

load_dotenv()  # must run before Config reads the environment

from .config import Config
from .extensions import csrf, db, limiter, login_manager, migrate


def create_app(overrides=None):
    app = Flask(__name__)
    # The host sits in front of the app; this recovers the visitor's real address.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is missing. Copy .env.example to .env.")

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    from .api import bp as api_bp
    from .auth import bp as auth_bp
    from .main import bp as main_bp
    from .models import User

    @login_manager.user_loader
    def load_user(value):
        user_id, _, fingerprint = value.partition(":")
        user = db.session.get(User, user_id)
        if user and fingerprint and hmac.compare_digest(user.fingerprint(), fingerprint):
            return user
        return None  # the password changed since this login, or an old-style session

    @app.after_request
    def security_headers(response):
        # Only our own files may run as scripts; this blocks injected code.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; "
            "style-src 'self' https://fonts.googleapis.com; style-src-attr 'unsafe-inline'; "
            "font-src https://fonts.gstatic.com; img-src 'self' data:; "
            "connect-src 'self' https://fonts.googleapis.com https://fonts.gstatic.com; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if app.config["SESSION_COOKIE_SECURE"]:  # only on the live HTTPS site
            response.headers["Strict-Transport-Security"] = "max-age=15552000"
        return response

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix="/api")
    return app
