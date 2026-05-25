"""
Seed multiple reviewer users.

Companion to seed_reviewer.py (the singular version). Assumes the 'reviewer'
role already exists (the singular script creates it on first run).

Idempotent: re-runnable. For each reviewer in REVIEWERS:
  - If the user exists, password is NOT changed (use --reset-passwords to
    overwrite).
  - If the role assignment exists, it's a no-op.

BEFORE RUNNING THIS SCRIPT:
  Edit the REVIEWERS list below to include the actual emails, names, and
  passwords you want. Generate strong passwords with:

    python3 -c "import secrets, string; alphabet = string.ascii_letters + string.digits + '!@#\$%^&*'; print(''.join(secrets.choice(alphabet) for _ in range(20)))"

  Run the command once per reviewer. Each output is one password.

  After running the script, share the passwords with the reviewers through
  a secure channel (Signal, iMessage, password manager) — never email or
  chat.

Usage (from backend/ directory):
    python -m scripts.seed_reviewers
    python -m scripts.seed_reviewers --reset-passwords
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models.role import Role
from app.models.user import User

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("seed_reviewers")


REVIEWER_ROLE_CODE = "reviewer"


# ----------------------------------------------------------------------------
# Reviewers to seed. Replace the placeholder strings with real values.
#
# WARNING: this file contains plaintext passwords once you fill it in. Do
# NOT commit the filled-in version to a public repo. After running the
# script, you can either:
#   (a) Reset the password values back to placeholders before committing,
#   (b) Add this filename to .gitignore so changes stop tracking, or
#   (c) Keep a separate local-only seed file (e.g. seed_reviewers_local.py)
#       that gitignore excludes.
# ----------------------------------------------------------------------------
REVIEWERS: list[dict[str, str]] = [
    {
        "email": "REPLACE_WITH_REVIEWER_1_EMAIL",
        "first_name": "REPLACE_WITH_FIRST_NAME",
        "last_name": "REPLACE_WITH_LAST_NAME",
        "password": "REPLACE_WITH_STRONG_PASSWORD_1",
    },
    {
        "email": "REPLACE_WITH_REVIEWER_2_EMAIL",
        "first_name": "REPLACE_WITH_FIRST_NAME",
        "last_name": "REPLACE_WITH_LAST_NAME",
        "password": "REPLACE_WITH_STRONG_PASSWORD_2",
    },
    # Add more reviewers by copying the dict above.
]


def _utc_now_naive() -> datetime:
    """Current UTC time as naive datetime, matching TIMESTAMP column semantics."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def get_reviewer_role(db: AsyncSession) -> Role:
    stmt = select(Role).where(Role.code == REVIEWER_ROLE_CODE)
    result = await db.execute(stmt)
    role = result.scalar_one_or_none()

    if role is None:
        raise RuntimeError(
            f"Role with code={REVIEWER_ROLE_CODE!r} not found. "
            "Run `python -m scripts.seed_reviewer` first to create the role."
        )

    logger.info("Using role '%s' (role_id=%s)", REVIEWER_ROLE_CODE, role.role_id)
    return role


async def get_or_create_user(
    db: AsyncSession,
    spec: dict[str, str],
    reset_password: bool,
) -> tuple[User, bool, bool]:
    """
    Returns (user, created, password_was_reset).
    """
    email = spec["email"].strip().lower()
    password = spec["password"]

    # Guard against committing placeholders to a live DB by accident.
    if email.startswith("REPLACE_WITH") or password.startswith("REPLACE_WITH"):
        raise RuntimeError(
            f"Refusing to seed user with placeholder values: {spec['email']}. "
            "Edit the REVIEWERS list in this file before running."
        )

    stmt = select(User).where(User.email == email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if user is not None:
        password_reset = False
        if reset_password:
            user.password_hash = hash_password(password)
            password_reset = True
            logger.info("Reset password for existing user %s", email)
        else:
            logger.info(
                "User %s already exists (user_id=%s); password unchanged",
                email,
                user.user_id,
            )
        return user, False, password_reset

    now = _utc_now_naive()
    user = User(
        email=email,
        password_hash=hash_password(password),
        email_verified=True,
        email_verified_at=now,
        is_active=True,
        first_name=spec["first_name"],
        last_name=spec["last_name"],
    )
    db.add(user)
    await db.flush()
    logger.info("Created user %s (user_id=%s)", email, user.user_id)
    return user, True, False


async def assign_role(db: AsyncSession, user: User, role: Role) -> bool:
    """
    Returns True if newly assigned, False if already present.
    """
    await db.refresh(user, attribute_names=["roles"])
    if role in user.roles:
        logger.info("User %s already has role '%s'", user.email, role.code)
        return False
    user.roles.append(role)
    logger.info("Assigned role '%s' to user %s", role.code, user.email)
    return True


async def main(reset_passwords: bool) -> int:
    summary: list[dict] = []

    async with AsyncSessionLocal() as db:
        try:
            role = await get_reviewer_role(db)

            for spec in REVIEWERS:
                try:
                    user, created, pwd_reset = await get_or_create_user(
                        db, spec, reset_passwords
                    )
                    role_assigned = await assign_role(db, user, role)
                    summary.append({
                        "email": spec["email"],
                        "created": created,
                        "password_reset": pwd_reset,
                        "role_assigned": role_assigned,
                        "error": None,
                    })
                except Exception as exc:
                    logger.exception("Failed for %s: %s", spec["email"], exc)
                    summary.append({
                        "email": spec["email"],
                        "created": False,
                        "password_reset": False,
                        "role_assigned": False,
                        "error": f"{type(exc).__name__}: {exc}",
                    })

            await db.commit()
        except Exception as exc:
            await db.rollback()
            logger.exception("Seed failed (rolled back): %s", exc)
            return 1

    logger.info("---")
    logger.info("Seed reviewers summary:")
    any_failures = False
    for row in summary:
        if row["error"]:
            any_failures = True
            logger.info("  %s : FAILED -- %s", row["email"], row["error"])
        else:
            status_bits = []
            if row["created"]:
                status_bits.append("created")
            else:
                status_bits.append("exists")
            if row["password_reset"]:
                status_bits.append("password reset")
            if row["role_assigned"]:
                status_bits.append("role assigned")
            logger.info("  %s : %s", row["email"], ", ".join(status_bits))

    return 1 if any_failures else 0


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Seed multiple reviewer users from the REVIEWERS list."
    )
    p.add_argument(
        "--reset-passwords",
        action="store_true",
        help="If a user exists, overwrite the password with the one in REVIEWERS.",
    )
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    sys.exit(asyncio.run(main(args.reset_passwords)))
