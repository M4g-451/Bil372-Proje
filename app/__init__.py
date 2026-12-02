"""
BIL372 - Yapay Zekâ Modelleri İçin Lisans Kontrol Sistemi (bilProje)
3 Katmanlı Flask + Saf pyodbc Web Uygulaması
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, redirect, session, url_for

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def create_app() -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.secret_key = os.getenv("FLASK_SECRET_KEY", "bil372-proje-secret-key")

    from app.routes.auth_routes import auth_bp
    from app.routes.moderasyon_routes import moderasyon_bp
    from app.routes.paket_routes import paket_bp
    from app.routes.proje_routes import proje_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(paket_bp)
    app.register_blueprint(proje_bp)
    app.register_blueprint(moderasyon_bp)

    @app.route("/")
    def index():
        if session.get("user"):
            return redirect(url_for("proje.projelerim"))
        return redirect(url_for("auth.login"))

    @app.context_processor
    def inject_session_user():
        return {"current_user": session.get("user")}

    return app
