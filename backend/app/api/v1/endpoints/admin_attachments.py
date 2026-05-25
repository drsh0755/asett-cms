"""Reviewer attachment download endpoint.

GET /api/v1/admin/attachments/{attachment_id}/download
  - Auth: reviewer role required (via require_reviewer dependency).
  - Looks up the ComplaintAttachment by its primary key (attachment_id),
    returns the file bytes with the original_filename in Content-Disposition.
  - 404 if the row is missing, soft-deleted, or the file is absent on disk.
"""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_reviewer
from app.models.complaint_attachment import ComplaintAttachment

router = APIRouter()


@router.get("/admin/attachments/{attachment_id}/download")
async def download_attachment(
    attachment_id: int,
    db: AsyncSession = Depends(get_db),
    _reviewer=Depends(require_reviewer),
):
    """Return the raw file bytes for a complaint attachment.

    Reviewers can download any attachment that hasn't been soft-deleted.
    There is no per-complaint ownership check beyond the role gate,
    matching how list/detail work.
    """
    result = await db.execute(
        select(ComplaintAttachment).where(
            ComplaintAttachment.attachment_id == attachment_id,
            ComplaintAttachment.is_deleted.is_(False),
        )
    )
    att = result.scalar_one_or_none()

    if att is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found",
        )

    file_path = Path(att.storage_path)
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File missing from storage",
        )

    return FileResponse(
        path=str(file_path),
        filename=att.original_filename,
        media_type=att.mime_type or "application/octet-stream",
    )