"""Seed or ensure the hidden Admin account exists from environment variables."""

import argparse
from datetime import date
import os
from pathlib import Path
import sys

_ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)

from sqlalchemy import func

from backend.database import SessionLocal, init_db
from backend.models import AccountStatus, User, UserRole
from backend.security import hash_password


def seed_admin(email: str, password: str, name: str = "Platform Admin") -> User:
    """Create or update a hidden Admin account."""
    init_db()
    normalized_email = email.strip().lower()
    with SessionLocal() as db:
        existing = (
            db.query(User)
            .filter(func.lower(User.email) == normalized_email)
            .first()
        )
        if existing is not None:
            if existing.role != UserRole.ADMIN:
                raise ValueError(
                    f"Account {normalized_email} exists with non-Admin role {existing.role.value}."
                )
            existing.password_hash = hash_password(password)
            existing.account_status = AccountStatus.ACTIVE
            db.add(existing)
            db.commit()
            db.refresh(existing)
            return existing

        admin = User(
            name=name.strip(),
            email=normalized_email,
            password_hash=hash_password(password),
            role=UserRole.ADMIN,
            account_status=AccountStatus.ACTIVE,
            activity_streak=1,
            last_active_date=date.today(),
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        return admin


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed hidden Admin user.")
    parser.add_argument(
        "--email",
        default=os.getenv("ADMIN_EMAIL", ""),
        help="Admin email (defaults to ADMIN_EMAIL env var).",
    )
    parser.add_argument(
        "--password",
        default=os.getenv("ADMIN_PASSWORD", ""),
        help="Admin password (defaults to ADMIN_PASSWORD env var).",
    )
    parser.add_argument(
        "--name",
        default=os.getenv("ADMIN_NAME", "Platform Admin"),
        help="Admin display name.",
    )
    args = parser.parse_args()

    if not args.email or not args.password:
        raise SystemExit(
            "Both --email/ADMIN_EMAIL and --password/ADMIN_PASSWORD are required."
        )

    admin = seed_admin(args.email, args.password, args.name)
    print(f"Seeded Admin user_id={admin.user_id} email={admin.email}")


if __name__ == "__main__":
    main()
