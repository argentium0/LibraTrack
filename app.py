"""LibraTrack — Modern Library Management System (Admin & Student Portals)."""

import calendar
import os
from datetime import datetime, timedelta
from flask import Flask

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

from config import Config
from db.connection import get_deployment_info
from services.auth_service import load_current_user
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.books import books_bp
from routes.members import members_bp
from routes.borrow import borrow_bp
from routes.reports import reports_bp
from routes.student import student_bp


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "templates"),
        static_folder=os.path.join(BASE_DIR, "static"),
    )
    app.config.from_object(Config)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(members_bp)
    app.register_blueprint(borrow_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(student_bp)

    # Template filters & context helpers
    @app.template_filter("fmt_date")
    def fmt_date(value) -> str:
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d")
        return "—"

    @app.template_filter("month_name")
    def month_name(month_num: int) -> str:
        try:
            return calendar.month_name[int(month_num)]
        except (ValueError, IndexError):
            return str(month_num)

    @app.context_processor
    def inject_globals():
        return {
            "current_user": load_current_user(),
            "deployment": get_deployment_info(),
            "now": datetime.now(),
        }

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=Config.DEBUG, port=5000)
