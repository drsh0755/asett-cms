"""POST /api/v1/guest/attachments — multipart upload for guest sessions.

Two-phase attachment pattern: this endpoint stages the file in
guest_staged_attachments. On complaint submit, staged rows scoped to the
verification_id are promoted into complaint_attachments.

Validation:
  - Extension must exist in allowed_file_types (case-insensitive).
  - Size must be <= max_size_mb for that extension.
  - Per-session cap: MAX_ATTACHMENTS_PER_SESSION (default 10).
"""

import hashlib
import secrets
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_guest, get_db
from app.core.config import settings
from app.models import (
    AllowedFileType,
    AttachmentType,
    GuestStagedAttachment,
    GuestVerification,
    StorageProvider,
    VirusScanStatus,
)
from app.schemas.attachments import StagedAttachmentOut

router = APIRouter()

MAX_ATTACHMENTS_PER_SESSION = 10
CHUNK_SIZE = 64 * 1024  # 64 KB


@router.post(
    "/guest/attachments",
    response_model=StagedAttachmentOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_guest_attachment(
    file: UploadFile = File(...),
    attachment_type_id: Optional[int] = Form(None),
    guest: GuestVerification = Depends(get_current_guest),
    db: AsyncSession = Depends(get_db),
) -> StagedAttachmentOut:
    # ----- per-session cap -----
    existing_count = await db.scalar(
        select(func.count())
        .select_from(GuestStagedAttachment)
        .where(GuestStagedAttachment.verification_id == guest.verification_id)
    )
    if existing_count >= MAX_ATTACHMENTS_PER_SESSION:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {MAX_ATTACHMENTS_PER_SESSION} attachments per session.",
        )

    # ----- filename + extension -----
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required.",
        )

    original_filename = file.filename
    ext = Path(original_filename).suffix.lower()
    if not ext:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must have an extension.",
        )

    # ----- extension allowlist -----
    allowed = await db.scalar(
        select(AllowedFileType).where(
            func.lower(AllowedFileType.extension) == ext,
            AllowedFileType.is_active.is_(True),
        )
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' is not allowed.",
        )

    # ----- attachment_type_id (optional, validated if present) -----
    if attachment_type_id is not None:
        at = await db.scalar(
            select(AttachmentType).where(
                AttachmentType.attachment_type_id == attachment_type_id,
                AttachmentType.is_active.is_(True),
            )
        )
        if not at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid attachment_type_id.",
            )

    # ----- stream to disk, hash, size-check -----
    upload_dir = Path(settings.UPLOAD_DIR) / "staged" / str(guest.verification_id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{secrets.token_urlsafe(16)}{ext}"
    stored_path = upload_dir / stored_filename

    max_bytes = allowed.max_size_mb * 1024 * 1024
    hasher = hashlib.sha256()
    total = 0

    try:
        with stored_path.open("wb") as out:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    out.close()
                    stored_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"File exceeds {allowed.max_size_mb} MB limit.",
                    )
                hasher.update(chunk)
                out.write(chunk)
    except HTTPException:
        raise
    except Exception:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save uploaded file.",
        )

    # ----- stage the row -----
    row = GuestStagedAttachment(
        verification_id=guest.verification_id,
        original_filename=original_filename,
        stored_filename=stored_filename,
        file_extension=ext,
        mime_type=file.content_type or allowed.mime_type,
        file_size_bytes=total,
        sha256_hex=hasher.hexdigest(),
        storage_provider=StorageProvider.LOCAL,
        storage_key=str(stored_path),
        virus_scan_status=VirusScanStatus.SKIPPED,
        attachment_type_id=attachment_type_id,
        expires_at=guest.session_expires_at,
    )
    db.add(row)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        stored_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to stage attachment.",
        )
    await db.refresh(row)

    return StagedAttachmentOut.model_validate(row)