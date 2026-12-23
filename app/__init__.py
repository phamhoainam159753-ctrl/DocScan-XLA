from __future__ import annotations

from flask import Flask

from app.config import RESOURCE_DIR, get_output_dir
from app.routes import register_routes


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=str(RESOURCE_DIR / "templates"),
        static_folder=str(RESOURCE_DIR / "static"),
    )
    app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024
    app.config["TEMPLATES_AUTO_RELOAD"] = True
    get_output_dir().mkdir(parents=True, exist_ok=True)
    register_routes(app)
    return app
