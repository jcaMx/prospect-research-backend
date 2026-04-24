from flask import Flask
from flask_cors import CORS

from ..config.settings import get_settings
from .routes import api_bp


def create_app() -> Flask:
    settings = get_settings()

    app = Flask(__name__)
    CORS(app, origins=settings.cors_origins)

    app.register_blueprint(api_bp)
    return app
