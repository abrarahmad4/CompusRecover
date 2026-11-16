"""
CampusRecover - Development Admin Bootstrap Utility
Provides an interactive or scriptable development CLI to initialize an authorized administrator account.

Security Rules:
- Requires an explicitly supplied password (minimum 8 characters).
- Never displays, echoes, or logs the plain-text password.
- Strictly refuses to run in production environments.
- Preserves all existing users, claims, and sample listings.

Usage:
    # Interactive prompt (masks password input)
    python manage_admin.py

    # Non-interactive CLI flags
    python manage_admin.py --name "Dev Admin" --email "dev.admin@campus.edu" --password "YourSecurePass123!"
"""

import sys
import argparse
import getpass
from backend import create_app
from backend.cli import bootstrap_admin_user, is_production_environment


def main():
    if is_production_environment():
        print(
            "\n[SECURITY ALERT] The admin bootstrap command is strictly forbidden in production environments.\n",
            file=sys.stderr
        )
        sys.exit(1)

    parser = argparse.ArgumentParser(
        description="CampusRecover Development Admin Bootstrap Utility (Refuses in Production)"
    )
    parser.add_argument("--name", help="Administrator display name")
    parser.add_argument("--email", help="Administrator email address")
    parser.add_argument(
        "--password",
        help="Administrator password (if omitted, you will be prompted securely with masked typing)"
    )

    args = parser.parse_args()

    # Collect name
    name = (args.name or "").strip()
    if not name:
        try:
            name = input("Enter Admin Full Name: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled.")
            sys.exit(1)

    # Collect email
    email = (args.email or "").strip().lower()
    if not email:
        try:
            email = input("Enter Admin Email Address: ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled.")
            sys.exit(1)

    # Collect password securely with masking
    if args.password:
        password = args.password
    else:
        try:
            password = getpass.getpass("Enter Admin Password (min 8 chars, input is hidden): ")
            confirm = getpass.getpass("Confirm Admin Password: ")
        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled.")
            sys.exit(1)

        if password != confirm:
            print("\n[ERROR] Passwords do not match. Administrator was not created.\n", file=sys.stderr)
            sys.exit(1)

    # Execute safe bootstrap
    app = create_app()
    success, msg = bootstrap_admin_user(name=name, email=email, password=password, app=app)

    if success:
        print(f"\n[SUCCESS] {msg}")
        print("Login URL:       http://127.0.0.1:5000/auth/login")
        print("Admin Dashboard: http://127.0.0.1:5000/admin/\n")
    else:
        print(f"\n[ERROR] {msg}\n", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
