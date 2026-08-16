"""
Seed development users.

Creates:

    admin
    analyst
    reviewer

Usage:

    python scripts/seed_database.py
"""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from sqlalchemy import select

from app.db.models import User
from app.db.session import SessionLocal
from app.auth.password import hash_password


# ================================================================
# DEVELOPMENT USERS
# ================================================================

USERS = [
    {
        "username": "admin",
        "email": "admin@enterprise.local",
        "password": "Admin@12345",
        "role": "admin",
    },
    {
        "username": "analyst",
        "email": "analyst@enterprise.local",
        "password": "Analyst@12345",
        "role": "analyst",
    },
    {
        "username": "reviewer",
        "email": "reviewer@enterprise.local",
        "password": "Reviewer@12345",
        "role": "reviewer",
    },
]


# ================================================================
# SEED USERS
# ================================================================

def seed_users() -> None:

    db = SessionLocal()

    try:

        created = 0
        updated = 0

        for user_data in USERS:

            username = user_data["username"]
            email = user_data["email"]

            user = db.execute(
                select(User).where(
                    User.username == username
                )
            ).scalar_one_or_none()

            if user is None:

                user = User(
                    username=username,
                    email=email,
                    password_hash=hash_password(
                        user_data["password"]
                    ),
                    role=user_data["role"],
                )

                if hasattr(
                    User,
                    "is_active",
                ):
                    user.is_active = True

                db.add(user)

                created += 1

                print(
                    f"Created {user_data['role']}: "
                    f"{email}"
                )

            else:

                user.email = email
                user.role = user_data["role"]

                if hasattr(
                    user,
                    "is_active",
                ):
                    user.is_active = True

                updated += 1

                print(
                    f"Updated {user_data['role']}: "
                    f"{email}"
                )

        db.commit()

        print()
        print("=" * 60)
        print("Database seed completed.")
        print("=" * 60)
        print(f"Created : {created}")
        print(f"Updated : {updated}")
        print()

        print("Development accounts:")
        print()
        print("ADMIN")
        print("  Email    : admin@enterprise.local")
        print("  Password : Admin@12345")
        print()
        print("ANALYST")
        print("  Email    : analyst@enterprise.local")
        print("  Password : Analyst@12345")
        print()
        print("REVIEWER")
        print("  Email    : reviewer@enterprise.local")
        print("  Password : Reviewer@12345")
        print()

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


# ================================================================
# ENTRY POINT
# ================================================================

if __name__ == "__main__":

    seed_users()