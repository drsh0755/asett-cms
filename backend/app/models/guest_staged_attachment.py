"""Guest staged attachment model.

Holds uploaded files for a guest session before the complaint is submitted.
On POST /api/v1/complaints, rows scoped to the submitting verification_id
are promoted into complaint_attachments and deleted from this table inside
the same transaction.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    CHAR,
    Enum,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    TIMESTAMP,
)
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.complaint_attachment import StorageProvider, VirusScanStatus


class GuestStagedAttachment(Base):
    __tablename__ = "guest_staged_attachments"

    staged_attachment_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        primary_key=True,
        autoincrement=True,
    )
    verification_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("guest_verifications.verification_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # File metadata
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(10), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(127), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_hex: Mapped[str] = mapped_column(CHAR(64), nullable=False)

    # Storage
    storage_provider: Mapped[StorageProvider] = mapped_column(
        Enum(StorageProvider, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=StorageProvider.LOCAL,
    )
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)

    # Virus scan
    virus_scan_status: Mapped[VirusScanStatus] = mapped_column(
        Enum(VirusScanStatus, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=VirusScanStatus.SKIPPED,
    )

    # Optional tag
    attachment_type_id: Mapped[Optional[int]] = mapped_column(
        TINYINT(unsigned=True),
        ForeignKey("attachment_types.attachment_type_id", ondelete="RESTRICT"),
        nullable=True,
    )

    # Lifecycle
    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, nullable=False, server_default="CURRENT_TIMESTAMP"
    )

    __table_args__ = (
        Index("idx_gsa_expires_at", "expires_at"),
    )