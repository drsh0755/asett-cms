"""
Smoke test: verify lookup-table models load and seed data is queryable.

Run from backend/ as:
    python -m scripts.verify_lookups

What it checks:
  1. All lookup model imports resolve without errors.
  2. SQLAlchemy mapper configuration succeeds (catches relationship/FK typos).
  3. Each lookup table has the EXACT expected row count.
  4. No table has duplicates on its unique-code/extension column.
  5. A simple FK join works (transaction_types -> complaint_types).
  6. Sample rows print, so you can eyeball the data.

Exact-count semantics are intentional: this script should fail if a row
is added or removed unexpectedly. If you intentionally add a new lookup
row, update EXPECTED_COUNTS in the same change.

Safe to run repeatedly.
"""

from __future__ import annotations

import asyncio
import logging
import sys

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.models import (
    AllowedFileType,
    AttachmentType,
    ComplaintStatus,
    ComplaintType,
    OrganizationType,
    State,
    Title,
    TransactionType,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("verify_lookups")


# Exact row counts after cleanup. Update these (in the same change) whenever
# you intentionally add or remove a lookup row.
EXPECTED_COUNTS = {
    ComplaintType: 4,
    TransactionType: 19,    # 8 Transactions + 6 Code Sets + 2 Unique IDs + 3 Operating Rules
    AttachmentType: 8,
    AllowedFileType: 7,     # .dat .docx .pdf .txt .xlsx .zip .edi
    OrganizationType: 7,    # HEALTH_PLAN, CLEARINGHOUSE, PROVIDER, BUSINESS_ASSOCIATE,
                            # THIRD_PARTY_ADMIN, EMPLOYER, OTHER
    Title: 6,               # Mr. Mrs. Ms. Miss Dr. Prof.
    State: 56,              # 50 states + DC + 5 territories
    ComplaintStatus: 12,    # DRAFT, SUBMITTED, RECEIVED, UNDER_REVIEW, PENDING_FAE,
                            # WITHDRAWAL_PENDING, WITHDRAWN, REFERRED_OCR, CLOSED,
                            # APPROVED_FOR_INTAKE, DENIED_FOR_INTAKE, NEEDS_MORE_INFO
}

# Models with a unique "code"-ish column we want to dedup-check. Maps
# Model -> column name to group by.
UNIQUE_COLUMNS = {
    ComplaintType: "code",
    TransactionType: "code",            # transaction_types has compound UNIQUE
    AttachmentType: "name",
    AllowedFileType: "extension",
    OrganizationType: "code",
    Title: "name",
    State: "code",
    ComplaintStatus: "code",
}


async def check_count(db: AsyncSession, model, expected: int) -> tuple[bool, int]:
    stmt = select(func.count()).select_from(model)
    result = await db.execute(stmt)
    actual = result.scalar_one()
    return actual == expected, actual


async def check_no_duplicates(
    db: AsyncSession, model, column_name: str
) -> tuple[bool, list[tuple]]:
    """Returns (passed, list_of_duplicate_rows)."""
    column = getattr(model, column_name)

    # For TransactionType, the UNIQUE constraint is compound — same code can
    # legitimately exist for different complaint types (it doesn't in our
    # seeds, but the constraint allows it). Group by both columns.
    if model is TransactionType:
        stmt = (
            select(TransactionType.complaint_type_id, column, func.count())
            .group_by(TransactionType.complaint_type_id, column)
            .having(func.count() > 1)
        )
    else:
        stmt = select(column, func.count()).group_by(column).having(func.count() > 1)

    result = await db.execute(stmt)
    rows = result.all()
    return len(rows) == 0, rows


async def check_join(db: AsyncSession) -> tuple[bool, str]:
    """Verify transaction_types correctly link to complaint_types."""
    stmt = (
        select(ComplaintType.code, func.count(TransactionType.transaction_type_id))
        .outerjoin(
            TransactionType,
            TransactionType.complaint_type_id == ComplaintType.complaint_type_id,
        )
        .group_by(ComplaintType.code)
        .order_by(ComplaintType.code)
    )
    result = await db.execute(stmt)
    rows = result.all()
    if not rows:
        return False, "no rows from join — complaint_types table is empty?"
    summary = ", ".join(f"{code}={count}" for code, count in rows)
    return True, summary


async def main() -> int:
    failures: list[str] = []

    async with AsyncSessionLocal() as db:
        logger.info("=== Row count checks (exact match) ===")
        for model, expected in EXPECTED_COUNTS.items():
            ok, actual = await check_count(db, model, expected)
            status = "OK" if ok else "FAIL"
            logger.info(
                "  [%s] %-22s expected %d, actual %d",
                status,
                model.__tablename__,
                expected,
                actual,
            )
            if not ok:
                failures.append(
                    f"{model.__tablename__}: expected {expected}, got {actual}"
                )

        logger.info("=== Duplicate checks ===")
        for model, col in UNIQUE_COLUMNS.items():
            ok, dups = await check_no_duplicates(db, model, col)
            status = "OK" if ok else "FAIL"
            if ok:
                logger.info("  [OK] %s.%s: no duplicates", model.__tablename__, col)
            else:
                logger.info("  [FAIL] %s.%s: %d duplicate group(s)",
                            model.__tablename__, col, len(dups))
                for dup in dups:
                    logger.info("       duplicate: %r", dup)
                failures.append(
                    f"{model.__tablename__} has duplicates on {col}: {dups}"
                )

        logger.info("=== FK join check ===")
        ok, detail = await check_join(db)
        status = "OK" if ok else "FAIL"
        logger.info("  [%s] complaint_types -> transaction_types: %s", status, detail)
        if not ok:
            failures.append(f"join check failed: {detail}")

        logger.info("=== Sample data ===")
        for model in [ComplaintType, AttachmentType, AllowedFileType, ComplaintStatus]:
            stmt = select(model).limit(1)
            result = await db.execute(stmt)
            row = result.scalar_one_or_none()
            if row is not None:
                logger.info("  %s sample: %r", model.__tablename__, row)

    logger.info("---")
    if failures:
        logger.error("VERIFICATION FAILED (%d issues):", len(failures))
        for f in failures:
            logger.error("  - %s", f)
        return 1

    logger.info("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))