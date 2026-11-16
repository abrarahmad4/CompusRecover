"""
CampusRecover - Configuration Module
Loads environment variables and sets up application configuration settings.
Uses absolute paths based on pathlib.Path to prevent sqlite3.OperationalError on Windows.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the project (CampusRecover root)
BASE_DIR = Path(__file__).resolve().parent.parent

# Standard instance directory: CampusRecover/instance
INSTANCE_DIR = BASE_DIR / "instance"
DEFAULT_DB_FILE = INSTANCE_DIR / "campusrecover.db"

# Load variables from .env file if it exists
load_dotenv(BASE_DIR / ".env")


def get_database_uri() -> str:
    """
    Returns the configured database URI.
    Defaults to an absolute SQLite URI pointing to instance/campusrecover.db.
    Ensures Windows paths use forward slashes (as_posix) so SQLite can reliably open the file.
    """
    env_db_url = os.getenv("DATABASE_URL", "").strip()
    if not env_db_url:
        return f"sqlite:///{DEFAULT_DB_FILE.resolve().as_posix()}"

    # If an SQLite URI is specified, ensure it resolves to an absolute path
    if env_db_url.startswith("sqlite:///"):
        path_part = env_db_url[len("sqlite:///"):].strip()
        db_path = Path(path_part)
        if not db_path.is_absolute():
            db_path = (BASE_DIR / db_path).resolve()
        return f"sqlite:///{db_path.as_posix()}"

    return env_db_url


class Config:
    """Base application configuration settings."""

    # Secret key for session management and CSRF protection
    SECRET_KEY = os.getenv("SECRET_KEY", "campusrecover-dev-fallback-secret-key-32chars")

    # Instance & Upload paths
    INSTANCE_PATH = INSTANCE_DIR
    UPLOAD_FOLDER = str((BASE_DIR / "frontend" / "static" / "images" / "uploads").resolve())

    # Database configuration
    SQLALCHEMY_DATABASE_URI = get_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # CSRF protection
    WTF_CSRF_ENABLED = True

    # University email domain restriction (empty means any valid email format is accepted)
    # Configure via ALLOWED_EMAIL_DOMAINS in .env (e.g. "university.edu,campus.edu")
    ALLOWED_EMAIL_DOMAINS = os.getenv("ALLOWED_EMAIL_DOMAINS", "").strip()

    # Standard categories as required for university lost-and-found
    ALLOWED_CATEGORIES = [
        'ID card',
        'bag',
        'laptop',
        'phone',
        'books',
        'bottle',
        'keys',
        'earphones',
        'clothing',
        'other'
    ]

    # Image upload configuration
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB maximum file upload size
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

    # Cloud Storage Configuration (Phase 2)
    AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING", None)
    AZURE_STORAGE_CONTAINER_NAME = os.getenv("AZURE_STORAGE_CONTAINER_NAME", "campusrecover-item-images")

    # Production University Single Sign-On (SSO) Integration Settings
    # Local development authentication remains active independently.
    # Official SSO endpoints/credentials must NOT be invented; they are supplied by University IT.
    UNIVERSITY_SSO_ENABLED = os.getenv("UNIVERSITY_SSO_ENABLED", "False").lower() in ("true", "1", "yes")
    UNIVERSITY_SSO_PROVIDER_NAME = os.getenv("UNIVERSITY_SSO_PROVIDER_NAME", "").strip()
    UNIVERSITY_SSO_METADATA_URL = os.getenv("UNIVERSITY_SSO_METADATA_URL", "").strip()
    UNIVERSITY_SSO_CLIENT_ID = os.getenv("UNIVERSITY_SSO_CLIENT_ID", "").strip()
    UNIVERSITY_SSO_CLIENT_SECRET = os.getenv("UNIVERSITY_SSO_CLIENT_SECRET", "").strip()
