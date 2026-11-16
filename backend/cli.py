"""
CampusRecover - Administrative CLI Management
Provides development-only commands for administrative bootstrapping.
Strictly forbidden from running in production environments.
Never logs or displays plain-text passwords.
"""

import os
import re
import sys
import click
from backend.extensions import db
from backend.models.user import User

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_production_environment() -> bool:
    """
    Checks whether the application is running in a production environment.
    Evaluates standard environment flags and configuration.
    """
    env_flags = [
        os.getenv("FLASK_ENV", "").strip().lower(),
        os.getenv("ENV", "").strip().lower(),
        os.getenv("APP_ENV", "").strip().lower(),
        os.getenv("ENVIRONMENT", "").strip().lower(),
    ]
    if any(flag == "production" for flag in env_flags):
        return True

    # If database points to an external cloud database without dev bypass, treat as production
    db_uri = os.getenv("DATABASE_URL", "").lower()
    if ("postgres" in db_uri or "azure" in db_uri) and not (
        os.getenv("ALLOW_DEV_ADMIN_ON_CLOUD", "").lower() in ("true", "1")
    ):
        return True

    return False


def bootstrap_admin_user(name: str, email: str, password: str, app=None) -> tuple[bool, str]:
    """
    Safely creates or updates an authorized user to the 'admin' role in development.
    Requires an explicitly supplied password.
    Refuses to run in production.
    Never prints or logs the plain-text password.
    Returns (success: bool, message: str).
    """
    if is_production_environment():
        return False, "SECURITY ALERT: The admin bootstrap command is strictly forbidden in production environments."

    name = (name or "").strip()
    email = (email or "").strip().lower()

    if not name or len(name) < 2 or len(name) > 100:
        return False, "Validation Error: Admin display name must be between 2 and 100 characters long."

    if not email or not EMAIL_REGEX.match(email):
        return False, "Validation Error: A valid email address is required."

    if not password or len(password) < 8:
        return False, "Validation Error: Password must be at least 8 characters long for administrative accounts."

    ctx = app.app_context() if app else None
    if ctx:
        ctx.push()

    try:
        user = User.query.filter_by(email=email).first()

        if user:
            # Upgrade existing user or reset admin password safely
            user.name = name
            user.role = "admin"
            user.set_password(password)
            action_taken = f"Existing account for '{email}' was updated with administrator privileges."
        else:
            # Create new administrator
            user = User(
                name=name,
                email=email,
                role="admin"
            )
            user.set_password(password)
            db.session.add(user)
            action_taken = f"New administrator account for '{email}' was created successfully."

        db.session.commit()
        return True, action_taken
    except Exception as exc:
        db.session.rollback()
        return False, f"Database Error: Could not save admin account: {exc}"
    finally:
        if ctx:
            ctx.pop()


@click.command("create-admin")
@click.option("--name", prompt="Admin Full Name", help="Display name for the administrator.")
@click.option("--email", prompt="Admin Email Address", help="Email address for the administrator.")
@click.option(
    "--password",
    prompt=True,
    hide_input=True,
    confirmation_prompt=True,
    help="Password for the administrator account (masked, not echoed)."
)
def create_admin_command(name, email, password):
    """
    Development-only command to bootstrap an authorized administrator account.
    Requires an explicitly supplied password, refuses in production, and never prints the password.
    """
    if is_production_environment():
        click.secho(
            "ERROR: The admin bootstrap command is strictly forbidden in production environments.",
            fg="red",
            bold=True
        )
        sys.exit(1)

    success, msg = bootstrap_admin_user(name=name, email=email, password=password)
    if success:
        click.secho(f"SUCCESS: {msg}", fg="green", bold=True)
        click.echo("You can now log in at /auth/login and access the Admin Dashboard at /admin/")
    else:
        click.secho(f"ERROR: {msg}", fg="red", bold=True)
        sys.exit(1)


def register_cli_commands(app):
    """Binds administrative CLI commands to the Flask application instance."""
    app.cli.add_command(create_admin_command)
