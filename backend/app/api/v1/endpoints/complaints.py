"""POST /api/v1/complaints — submit a guest complaint."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_guest, get_db
from app.models import ComplaintAttachment, GuestVerification
from app.schemas.complaints import ComplaintSubmitRequest, ComplaintSubmitResponse
from app.services.complaint_submission_service import submit_complaint

router = APIRouter()


@router.post(
    "/complaints",
    response_model=ComplaintSubmitResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_complaint(
    payload: ComplaintSubmitRequest,
    guest: GuestVerification = Depends(get_current_guest),
    db: AsyncSession = Depends(get_db),
) -> ComplaintSubmitResponse:
    complaint = await submit_complaint(db=db, guest=guest, payload=payload)

    attachment_count = await db.scalar(
        select(func.count())
        .select_from(ComplaintAttachment)
        .where(ComplaintAttachment.complaint_id == complaint.complaint_id)
    )

    return ComplaintSubmitResponse(
        complaint_id=complaint.complaint_id,
        tracking_id=complaint.tracking_id,
        status="RECEIVED",
        attachment_count=attachment_count or 0,
    )