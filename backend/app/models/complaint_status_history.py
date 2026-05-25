"""
ComplaintStatusHistory: audit trail of every status transition.

One row per state change. The from_status_id can be NULL for the initial
transition (when a complaint is first created and moves into RECEIVED from
nothing). Reviewer notes live in the `notes` column.

This IS the reviewer audit log for the showcase — we explicitly chose not
to create a separate complaint_reviews table since this one already
captures everything we need:
  - Who changed the status (changed_by_user_id)
  - When (changed_at)
  - From what to what (from_status_id, to_status_id)
  - Why (notes — the reviewer's free-text rationale)
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, ForeignKey, SmallInteger, TIMESTAMP, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.base import Base


class ComplaintStatusHistory(Base):
    __tablename__ = "complaint_status_history"

    history_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    complaint_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("complaints.complaint_id", ondelete="CASCADE"),
        nullable=False,
    )
    from_status_id: Mapped[Optional[int]] = mapped_column(
        SmallInteger, ForeignKey("complaint_statuses.status_id"), nullable=True
    )
    to_status_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("complaint_statuses.status_id"), nullable=False
    )
    changed_by_user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.current_timestamp()
    )

    def __repr__(self) -> str:
        return (
            f"<ComplaintStatusHistory id={self.history_id} "
            f"complaint_id={self.complaint_id} "
            f"{self.from_status_id}->{self.to_status_id}>"
        )