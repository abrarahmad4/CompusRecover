"""
CampusRecover - Application Factory
Initializes Flask application, binds extensions, ensures writable instance and upload folders,
registers blueprints, manages session user loading, and initializes database tables.
"""

from pathlib import Path
import shutil
import logging
from flask import Flask, session, g
from backend.config import Config, BASE_DIR, INSTANCE_DIR
from backend.extensions import db, csrf

logger = logging.getLogger(__name__)


def create_app(config_class=Config):
    """
    Creates and configures an instance of the Flask application.
    """
    base_dir = Path(BASE_DIR)
    template_dir = base_dir / "frontend" / "templates"
    static_dir = base_dir / "frontend" / "static"
    instance_dir = Path(getattr(config_class, "INSTANCE_PATH", INSTANCE_DIR))

    app = Flask(
        __name__,
        template_folder=str(template_dir),
        static_folder=str(static_dir),
        instance_path=str(instance_dir)
    )

    # Load configuration
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    csrf.init_app(app)

    # 1. Ensure instance directory exists and is writable
    try:
        instance_dir.mkdir(parents=True, exist_ok=True)
        # Verify write permissions using a temporary probe file
        test_probe = instance_dir / ".write_probe"
        test_probe.touch()
        test_probe.unlink(missing_ok=True)
    except Exception as exc:
        app.logger.error("Failed to prepare writable instance directory '%s': %s", instance_dir, exc)
        raise RuntimeError(
            f"Cannot write to database instance directory '{instance_dir}'. "
            f"Please verify folder permissions. Details: {exc}"
        ) from exc

    # 2. Preserve existing user data by copying legacy database file if new one doesn't exist
    target_db_file = instance_dir / "campusrecover.db"
    legacy_db_file = base_dir / "database" / "campus_recover.db"
    if not target_db_file.exists() and legacy_db_file.exists():
        try:
            shutil.copy2(legacy_db_file, target_db_file)
            app.logger.info("Preserved existing data: Copied legacy database to %s", target_db_file)
        except Exception as exc:
            app.logger.warning("Could not copy legacy database file: %s", exc)

    # 3. Ensure upload folder exists
    upload_folder = app.config.get("UPLOAD_FOLDER")
    if upload_folder:
        try:
            Path(upload_folder).mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            app.logger.warning("Could not create upload directory '%s': %s", upload_folder, exc)

    # User session handler
    from backend.models.user import User

    @app.before_request
    def load_logged_in_user():
        user_id = session.get("user_id")
        if user_id is None:
            g.user = None
        else:
            g.user = db.session.get(User, user_id)

    @app.context_processor
    def inject_current_user():
        return {"current_user": g.user}

    # Register blueprints (routes)
    from backend.routes.main_routes import main_bp
    from backend.routes.auth_routes import auth_bp
    from backend.routes.item_routes import item_bp
    from backend.routes.admin_routes import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(item_bp, url_prefix="/items")
    app.register_blueprint(admin_bp)

    # Register development CLI commands
    from backend.cli import register_cli_commands
    register_cli_commands(app)

    # Automatically create tables for SQLite in local development with clear error handling
    try:
        with app.app_context():
            db.create_all()
            # Perform lightweight SQLite column additions if upgrading existing database
            inspector = db.inspect(db.engine)
            if "items" in inspector.get_table_names():
                item_columns = [col["name"] for col in inspector.get_columns("items")]
                if "date_lost_or_found" not in item_columns:
                    with db.engine.connect() as conn:
                        conn.execute(db.text("ALTER TABLE items ADD COLUMN date_lost_or_found DATE"))
                        conn.commit()
    except Exception as exc:
        db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
        app.logger.error("Database initialization failed for URI '%s': %s", db_uri, exc)
        raise RuntimeError(
            f"Database initialization failed with URI '{db_uri}'. "
            f"Verify the instance folder exists and is writable. Error: {exc}"
        ) from exc

    return app
