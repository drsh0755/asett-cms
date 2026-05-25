"""GET /api/v1/lookups — all reference data in one response.

Public endpoint. Used by the guest complaint form to populate dropdowns
without 8 separate API calls.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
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
from app.schemas.lookups import LookupsResponse

router = APIRouter()


@router.get("/lookups", response_model=LookupsResponse)
async def get_lookups(db: AsyncSession = Depends(get_db)) -> LookupsResponse:
    complaint_types = (await db.scalars(select(ComplaintType).order_by(ComplaintType.sort_order))).all()
    transaction_types = (await db.scalars(select(TransactionType).order_by(TransactionType.sort_order))).all()
    attachment_types = (await db.scalars(select(AttachmentType).order_by(AttachmentType.sort_order))).all()
    allowed_file_types = (await db.scalars(select(AllowedFileType).order_by(AllowedFileType.extension))).all()
    organization_types = (await db.scalars(select(OrganizationType).order_by(OrganizationType.sort_order))).all()
    titles = (await db.scalars(select(Title).order_by(Title.sort_order))).all()
    states = (await db.scalars(select(State).order_by(State.name))).all()
    complaint_statuses = (await db.scalars(select(ComplaintStatus).order_by(ComplaintStatus.sort_order))).all()

    return LookupsResponse(
        complaint_types=complaint_types,
        transaction_types=transaction_types,
        attachment_types=attachment_types,
        allowed_file_types=allowed_file_types,
        organization_types=organization_types,
        titles=titles,
        states=states,
        complaint_statuses=complaint_statuses,
    )