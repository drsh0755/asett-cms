"""
Seed the 'reviewer' role and one reviewer user.

Idempotent: safe to run repeatedly. If the role exists, it's reused. If the
user exists, the password is NOT changed (run with --reset-password to
overwrite). If the role assignment exists, it's a no-op.

Usage (from backend/ directory):
    python -m scripts.seed_reviewer
    python -m scripts.seed_reviewer --email demo@example.com --password 'S3cure!Demo'
    python -m scripts.seed_reviewer --reset-password

Defaults (override with flags or env):
    REVIEWER_EMAIL    default: reviewer@asett.local
    REVIEWER_PASSWORD default: ReviewerDemo!2026

The seeded user is created with email_verified=True and is_active=True so
it can log in immediately. MFA still applies via the normal login flow.

Timestamps: stored as UTC-naive to match TIMESTAMP columns. MySQL TIMESTAMP
stores UTC internally; we keep the application-side value naive for
consistency with the rest of the schema.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import sys
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models.role import Role
from app.models.user import User

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("seed_reviewer")


REVIEWER_ROLE_CODE = "reviewer"
REVIEWER_ROLE_NAME = "Complaint Reviewer"
REVIEWER_ROLE_DESCRIPTION = (
    "Authorized to view submitted complaints and record intake decisions."
)

# Required NOT-NULL fields on User with no server default. Adjust these if
# you want a different display name for the seeded reviewer.
REVIEWER_FIRST_NAME = "Demo"
REVIEWER_LAST_NAME = "Reviewer"


def _utc_now_naive() -> datetime:
    """Current UTC time as naive datetime, matching TIMESTAMP column semantics."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def get_or_create_role(db: AsyncSession) -> Role:
    stmt = select(Role).where(Role.code == REVIEWER_ROLE_CODE)
    result = await db.execute(stmt)
    role = result.scalar_one_or_none()

    if role is not None:
        logger.info("Role '%s' already exists (role_id=%s)", REVIEWER_ROLE_CODE, role.role_id)
        return role

    role = Role(
        code=REVIEWER_ROLE_CODE,
        name=REVIEWER_ROLE_NAME,
        description=REVIEWER_ROLE_DESCRIPTION,
        is_active=True,
    )
    db.add(role)
    await db.flush()  # populate role.role_id without committing yet
    logger.info("Created role '%s' (role_id=%s)", REVIEWER_ROLE_CODE, role.role_id)
    return role


async def get_or_create_user(
    db: AsyncSession,
    email: str,
    password: str,
    reset_password: bool,
) -> tuple[User, bool, bool]:
    """
    Returns (user, created, password_was_reset).
    """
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
        # NOT NULL columns on User with no defaults:
        first_name=REVIEWER_FIRST_NAME,
        last_name=REVIEWER_LAST_NAME,
        # All other columns either have defaults or are nullable.
    )
    db.add(user)
    await db.flush()
    logger.info("Created user %s (user_id=%s)", email, user.user_id)
    return user, True, False


async def assign_role(db: AsyncSession, user: User, role: Role) -> bool:
    """
    Returns True if newly assigned, False if already present.
    """
    # Refresh the relationship to be sure we have current state.
    await db.refresh(user, attribute_names=["roles"])
    if role in user.roles:
        logger.info("User %s already has role '%s'", user.email, role.code)
        return False
    user.roles.append(role)
    logger.info("Assigned role '%s' to user %s", role.code, user.email)
    return True


async def main(email: str, password: str, reset_password: bool) -> int:
    async with AsyncSessionLocal() as db:
        try:
            role = await get_or_create_role(db)
            user, user_created, password_reset = await get_or_create_user(
                db, email, password, reset_password
            )
            role_assigned = await assign_role(db, user, role)

            await db.commit()
        except Exception as exc:
            await db.rollback()
            logger.exception("Seed failed: %s", exc)
            return 1

    logger.info("---")
    logger.info("Seed complete.")
    logger.info("  Reviewer email: %s", email)
    if user_created or password_reset:
        logger.info("  Reviewer password: %s", password)
    else:
        logger.info("  Reviewer password: (unchanged from previous run)")
    logger.info(
        "  Status: user_created=%s, password_reset=%s, role_assigned=%s",
        user_created,
        password_reset,
        role_assigned,
    )
    return 0


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Seed reviewer role and user.")
    p.add_argument(
        "--email",
        default=os.environ.get("REVIEWER_EMAIL", "reviewer@example.com"),
        help="Reviewer email (default: REVIEWER_EMAIL env or reviewer@asett.local)",
    )
    p.add_argument(
        "--password",
        default=os.environ.get("REVIEWER_PASSWORD", "ReviewerDemo!2026"),
        help="Reviewer password (default: REVIEWER_PASSWORD env or ReviewerDemo!2026)",
    )
    p.add_argument(
        "--reset-password",
        action="store_true",
        help="If the user exists, overwrite the password.",
    )
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    sys.exit(asyncio.run(main(args.email, args.password, args.reset_password)))