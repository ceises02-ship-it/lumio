from dotenv import load_dotenv
from flask import Flask

load_dotenv()  # must run before Config reads the environment

from .config import Config
from .extensions import csrf, db, migrate


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is missing. Copy .env.example to .env.")

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    from .api import bp as api_bp
    from .main import bp as main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix="/api")
    return app
