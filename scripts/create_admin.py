"""
Create or update the first administrator account.

Usage:

    python scripts/create_admin.py

The script reads configuration from the application's
environment and creates an admin user in PostgreSQL.
"""

from __future__ import annotations

import getpass
import sys
from pathlib import Path

# ------------------------------------------------------------------
# Make project root importable when running:
#
#     python scripts/create_admin.py
# ------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from sqlalchemy import select

from app.db.models import User
from app.db.session import SessionLocal
from app.auth.password import hash_password


# ================================================================
# CONSTANTS
# ================================================================

DEFAULT_ADMIN_EMAIL = "admin@enterprise.local"
DEFAULT_ADMIN_USERNAME = "admin"


# ================================================================
# HELPERS
# ================================================================

def ask_required(
    message: str,
    default: str | None = None,
) -> str:

    if default:
        value = input(
            f"{message} [{default}]: "
        ).strip()

        return value or default

    while True:

        value = input(
            f"{message}: "
        ).strip()

        if value:
            return value

        print("This value is required.")


def ask_password() -> str:

    while True:

        password = getpass.getpass(
            "Admin password: "
        )

        confirm = getpass.getpass(
            "Confirm password: "
        )

        if not password:
            print("Password cannot be empty.")
            continue

        if len(password) < 8:
            print(
                "Password must contain at least 8 characters."
            )
            continue

        if password != confirm:
            print("Passwords do not match.")
            continue

        return password


# ================================================================
# CREATE ADMIN
# ================================================================

def create_admin() -> None:

    print()
    print("=" * 60)
    print(" Enterprise Compliance Agent - Create Admin")
    print("=" * 60)
    print()

    username = ask_required(
        "Admin username",
        DEFAULT_ADMIN_USERNAME,
    )

    email = ask_required(
        "Admin email",
        DEFAULT_ADMIN_EMAIL,
    ).lower()

    password = ask_password()

    db = SessionLocal()

    try:

        # ----------------------------------------------------------
        # Check existing username
        # ----------------------------------------------------------

        existing_username = db.execute(
            select(User).where(
                User.username == username
            )
        ).scalar_one_or_none()

        if existing_username:

            print(
                f"\nUser '{username}' already exists."
            )

            if existing_username.role != "admin":

                existing_username.role = "admin"

                if hasattr(
                    existing_username,
                    "is_active",
                ):
                    existing_username.is_active = True

                db.commit()

                print(
                    "Existing user has been promoted to admin."
                )

            else:

                print(
                    "Existing user is already an admin."
                )

            return

        # ----------------------------------------------------------
        # Check existing email
        # ----------------------------------------------------------

        existing_email = db.execute(
            select(User).where(
                User.email == email
            )
        ).scalar_one_or_none()

        if existing_email:

            print(
                f"\nEmail '{email}' is already registered."
            )

            if existing_email.role != "admin":

                existing_email.role = "admin"

                if hasattr(
                    existing_email,
                    "is_active",
                ):
                    existing_email.is_active = True

                db.commit()

                print(
                    "Existing account has been promoted to admin."
                )

            else:

                print(
                    "Existing account is already an admin."
                )

            return

        # ----------------------------------------------------------
        # Create user
        # ----------------------------------------------------------

        admin = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            role="admin",
        )

        if hasattr(
            User,
            "is_active",
        ):
            admin.is_active = True

        db.add(admin)

        db.commit()

        db.refresh(admin)

        print()
        print("Admin account created successfully.")
        print()
        print(f"Username : {username}")
        print(f"Email    : {email}")
        print("Role     : admin")
        print()

    except Exception as exc:

        db.rollback()

        print()
        print("Failed to create admin.")
        print(f"Error: {exc}")
        print()

        raise

    finally:

        db.close()


# ================================================================
# ENTRY POINT
# ================================================================

if __name__ == "__main__":

    create_admin()