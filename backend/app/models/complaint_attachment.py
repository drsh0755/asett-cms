"""
ComplaintAttachment: a file uploaded as part of a complaint submission.

Many-per-complaint. Files are stored on disk (see UPLOAD_DIR in settings)
with a generated stored_filename to avoid collisions and path-traversal
attacks. The original_filename is preserved for display only.

Schema fields the showcase populates:
  - complaint_id, attachment_type_id (required)
  - original_filename, stored_filename, storage_path
  - file_size_bytes, mime_type, file_extension
  - uploaded_by_user_id (for registered) OR uploaded_guest_email (for guest)

Schema fields the showcase ignores (left at defaults):
  - file_hash_sha256 (no integrity verification in showcase)
  - virus_scan_status='skipped' (no AV integration)
  - storage_provider='local'
  - is_deleted / deleted_at / deleted_by (no delete UI in showcase)
  - uploaded_after_submission (showcase guests can't upload post-submit)
"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    CHAR,
    Enum as SAEnum,
    ForeignKey,
    SmallInteger,
    String,
    TIMESTAMP,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.base import Base


class StorageProvider(str, enum.Enum):
    LOCAL = "local"
    S3 = "s3"
    AZURE = "azure"


class VirusScanStatus(str, enum.Enum):
    PENDING = "pending"
    CLEAN = "clean"
    INFECTED = "infected"
    ERROR = "error"
    SKIPPED = "skipped"


class ComplaintAttachment(Base):
    __tablename__ = "complaint_attachments"

    attachment_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    complaint_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("complaints.complaint_id", ondelete="CASCADE"),
        nullable=False,
    )
    attachment_type_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("attachment_types.attachment_type_id"),
        nullable=False,
    )

    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    storage_provider: Mapped[StorageProvider] = mapped_column(
        SAEnum(StorageProvider, values_callable=lambda x: [e.value for e in x]),
        default=StorageProvider.LOCAL,
    )
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(10), nullable=False)
    file_hash_sha256: Mapped[Optional[str]] = mapped_column(CHAR(64), nullable=True)

    uploaded_by_user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    uploaded_guest_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    uploaded_after_submission: Mapped[bool] = mapped_column(Boolean, default=False)

    virus_scan_status: Mapped[VirusScanStatus] = mapped_column(
        SAEnum(VirusScanStatus, values_callable=lambda x: [e.value for e in x]),
        default=VirusScanStatus.PENDING,
    )
    virus_scan_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)
    virus_scan_result: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)
    deleted_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.current_timestamp()
    )

    def __repr__(self) -> str:
        return (
            f"<ComplaintAttachment id={self.attachment_id} "
            f"complaint_id={self.complaint_id} "
            f"file={self.original_filename!r}>"
        )