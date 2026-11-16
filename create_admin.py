"""
CampusRecover - Administrator Account Management Utility
Allows creating an administrator account or granting admin privileges safely
without hardcoding or exposing passwords in source code.
Usage:
    python create_admin.py
    or non-interactively with environment variables:
    ADMIN_NAME="Admin" ADMIN_EMAIL="admin@campus.edu" ADMIN_PASSWORD="password" python create_admin.py
"""

import os
import sys
import getpass
from backend import create_app
from backend.extensions import db
from backend.models.user import User


def setup_admin():
    app = create_app()
    with app.app_context():
        print("=" * 60)
        print("CampusRecover - Safe Administrator Provisioning")
        print("=" * 60)

        # Check environment variables first (useful for automated setups)
        env_name = os.getenv("ADMIN_NAME")
        env_email = os.getenv("ADMIN_EMAIL")
        env_password = os.getenv("ADMIN_PASSWORD")

        if env_email and env_password:
            name = env_name or "System Administrator"
            email = env_email.strip().lower()
            password = env_password
        else:
            try:
                name = input("Enter Admin Full Name [System Administrator]: ").strip() or "System Administrator"
                email = input("Enter Admin Email (e.g., admin@campus.edu): ").strip().lower()
                if not email or "@" not in email:
                    print("Error: A valid email address is required.")
                    sys.exit(1)

                password = getpass.getpass("Enter Admin Password (min 6 chars): ")
                if len(password) < 6:
                    print("Error: Password must be at least 6 characters.")
                    sys.exit(1)

                confirm_password = getpass.getpass("Confirm Admin Password: ")
                if password != confirm_password:
                    print("Error: Passwords do not match.")
                    sys.exit(1)
            except (KeyboardInterrupt, EOFError):
                print("\nOperation cancelled.")
                sys.exit(0)

        user = User.query.filter_by(email=email).first()
        if user:
            print(f"User with email '{email}' already exists.")
            user.role = "admin"
            user.name = name
            user.set_password(password)
            db.session.commit()
            print(f"Success: User '{email}' has been promoted to Administrator.")
        else:
            new_admin = User(
                name=name,
                email=email,
                role="admin"
            )
            new_admin.set_password(password)
            db.session.add(new_admin)
            db.session.commit()
            print(f"Success: Administrator account '{email}' created successfully.")
        print("=" * 60)


if __name__ == "__main__":
    setup_admin()
