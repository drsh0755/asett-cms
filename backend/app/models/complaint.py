"""
Complaint: the parent row for every complaint filed in ASETT.

Each complaint has:
  - Either a user_id (registered submitter) OR a guest_verification_id +
    guest_email + is_guest_submission=TRUE (unregistered submitter).
  - One Complainant (1:1) describing the person/org filing.
  - One FiledAgainstEntity (1:1) describing the org being complained about.
  - Zero or more ComplaintAttachment rows.
  - A status_id pointing at complaint_statuses; every transition is logged
    in complaint_status_history.

Three ID columns serve different purposes:
  - tracking_id: short public ID like 'CM-25-03343', set on submission.
  - reference_number: longer formal ID for CMS internal use. Not populated
    in the showcase.
  - temporary_tracking_id: placeholder for drafts (not used in showcase).

Workflow columns (current_step, completion_progress, last_saved_at) support
the draft-and-resume flow for registered users; the showcase ignores them.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    ForeignKey,
    SmallInteger,
    String,
    TIMESTAMP,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.base import Base


class Complaint(Base):
    __tablename__ = "complaints"

    complaint_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    tracking_id: Mapped[Optional[str]] = mapped_column(String(20), unique=True, nullable=True)
    reference_number: Mapped[Optional[str]] = mapped_column(String(30), unique=True, nullable=True)
    temporary_tracking_id: Mapped[Optional[str]] = mapped_column(String(20), unique=True, nullable=True)

    # Ownership: either user_id (registered) or guest_verification_id+guest_email.
    user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    guest_verification_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("guest_verifications.verification_id", ondelete="SET NULL"),
        nullable=True,
    )
    guest_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_guest_submission: Mapped[bool] = mapped_column(Boolean, default=False)

    # Complaint classification.
    complaint_type_id: Mapped[Optional[int]] = mapped_column(
        SmallInteger, ForeignKey("complaint_types.complaint_type_id"), nullable=True
    )
    transaction_type_id: Mapped[Optional[int]] = mapped_column(
        # transaction_types PK is SMALLINT UNSIGNED in MySQL, mapped to Integer here.
        # Using Integer (not SmallInteger) lets SQLAlchemy issue the right comparisons
        # against MySQL's auto-widened result type. Either works at the SQL level.
        SmallInteger,
        ForeignKey("transaction_types.transaction_type_id"),
        nullable=True,
    )

    # Complaint details (per manual section 4.2.3 / 5.4).
    complaint_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    incident_occurred_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    previous_complaint_tracking_id: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    actions_taken_to_resolve: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    charging_fee_to_conduct_transaction: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # From complainant page (manual 4.2.5): consent to share identifiable info.
    # Stored on the complaint row (not complainant) because it's a property of
    # the submission, not of the person.
    consent_to_share_info: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    # Status + workflow.
    status_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("complaint_statuses.status_id"), nullable=False
    )
    current_step: Mapped[int] = mapped_column(SmallInteger, default=1)
    completion_progress: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    submission_date: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)

    # Withdrawal (manual 4.2.8.1). Not used in showcase but schema-complete.
    withdrawal_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    withdrawal_requested_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)
    withdrawal_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    withdrawal_approved: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    withdrawal_decision_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)
    withdrawal_decision_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )

    # OCR referral (HIPAA Privacy complaints get redirected). Not used in showcase.
    referred_to_ocr: Mapped[bool] = mapped_column(Boolean, default=False)
    referred_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)
    referral_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Reviewer assignment. The showcase uses this when a reviewer takes action.
    assigned_to_user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    assigned_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.current_timestamp()
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )
    last_saved_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)

    def __repr__(self) -> str:
        return f"<Complaint id={self.complaint_id} tracking={self.tracking_id!r} status={self.status_id}>"