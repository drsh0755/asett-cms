"""Reviewer (admin) complaint endpoints.

- GET  /admin/complaints           — list with filter + sort
- GET  /admin/complaints/{id}      — full detail (nested)
- POST /admin/complaints/{id}/action — approve / deny / needs_more_info

All require an authenticated user with the 'reviewer' role.
"""

from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db, require_reviewer
from app.models import (
    Address,
    Complainant,
    Complaint,
    ComplaintAttachment,
    ComplaintStatus,
    ComplaintStatusHistory,
    ComplaintType,
    FiledAgainstEntity,
    OrganizationType,
    State,
    Title,
    TransactionType,
    User,
    AttachmentType,
)
from app.schemas.admin_complaints import (
    AddressOut,
    AttachmentOut,
    ComplainantOut,
    ComplaintActionRequest,
    ComplaintActionResponse,
    ComplaintDetailResponse,
    ComplaintListItem,
    ComplaintListResponse,
    FaeOut,
    StatusHistoryEntry,
)

router = APIRouter()

ACTION_TO_STATUS_CODE = {
    "approve": "APPROVED_FOR_INTAKE",
    "deny": "DENIED_FOR_INTAKE",
    "needs_more_info": "NEEDS_MORE_INFO",
}


# =====================================================================
# LIST
# =====================================================================

@router.get("/admin/complaints", response_model=ComplaintListResponse)
async def list_complaints(
    status_code: Optional[str] = Query(None, alias="status"),
    sort: Literal["newest", "oldest"] = Query("newest"),
    limit: int = Query(200, ge=1, le=500),
    _user: User = Depends(require_reviewer),
    db: AsyncSession = Depends(get_db),
) -> ComplaintListResponse:
    # Base query joining the bits the list view needs
    stmt = (
        select(
            Complaint.complaint_id,
            Complaint.tracking_id,
            Complaint.submission_date,
            Complaint.created_at,
            ComplaintStatus.code.label("status_code"),
            ComplaintStatus.name.label("status_name"),
            ComplaintType.code.label("complaint_type_code"),
            ComplaintType.name.label("complaint_type_name"),
            Complainant.first_name,
            Complainant.last_name,
            FiledAgainstEntity.fae_organization_name,
        )
        .join(ComplaintStatus, ComplaintStatus.status_id == Complaint.status_id)
        .outerjoin(ComplaintType, ComplaintType.complaint_type_id == Complaint.complaint_type_id)
        .outerjoin(Complainant, Complainant.complaint_id == Complaint.complaint_id)
        .outerjoin(FiledAgainstEntity, FiledAgainstEntity.complaint_id == Complaint.complaint_id)
    )

    if status_code:
        stmt = stmt.where(ComplaintStatus.code == status_code)

    if sort == "newest":
        stmt = stmt.order_by(Complaint.created_at.desc())
    else:
        stmt = stmt.order_by(Complaint.created_at.asc())

    stmt = stmt.limit(limit)

    rows = (await db.execute(stmt)).all()

    items = [
        ComplaintListItem(
            complaint_id=r.complaint_id,
            tracking_id=r.tracking_id,
            status_code=r.status_code,
            status_name=r.status_name,
            complaint_type_code=r.complaint_type_code,
            complaint_type_name=r.complaint_type_name,
            complainant_name=(
                f"{r.first_name} {r.last_name}".strip()
                if r.first_name or r.last_name
                else None
            ),
            fae_organization_name=r.fae_organization_name,
            submission_date=r.submission_date,
            created_at=r.created_at,
        )
        for r in rows
    ]

    return ComplaintListResponse(total=len(items), items=items)


# =====================================================================
# DETAIL
# =====================================================================

@router.get("/admin/complaints/{complaint_id}", response_model=ComplaintDetailResponse)
async def get_complaint_detail(
    complaint_id: int = Path(..., ge=1),
    _user: User = Depends(require_reviewer),
    db: AsyncSession = Depends(get_db),
) -> ComplaintDetailResponse:
    complaint = await db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found.",
        )

    # --- status ---
    status_row = await db.get(ComplaintStatus, complaint.status_id)

    # --- complaint type / transaction type ---
    ct = (
        await db.get(ComplaintType, complaint.complaint_type_id)
        if complaint.complaint_type_id else None
    )
    tt = (
        await db.get(TransactionType, complaint.transaction_type_id)
        if complaint.transaction_type_id else None
    )

    # --- complainant + address + title + org type ---
    complainant = await db.scalar(
        select(Complainant).where(Complainant.complaint_id == complaint_id)
    )
    if not complainant:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Complaint is missing complainant data.",
        )
    cp_addr = await db.get(Address, complainant.address_id)
    cp_state = await db.get(State, cp_addr.state_id) if cp_addr else None
    cp_title = await db.get(Title, complainant.title_id) if complainant.title_id else None
    cp_org_type = await db.get(OrganizationType, complainant.org_type_id) if complainant.org_type_id else None

    complainant_out = ComplainantOut(
        complainant_id=complainant.complainant_id,
        title_name=cp_title.name if cp_title else None,
        first_name=complainant.first_name,
        middle_initial=complainant.middle_initial,
        last_name=complainant.last_name,
        organization_name=complainant.organization_name,
        org_type_code=cp_org_type.code if cp_org_type else None,
        org_type_name=cp_org_type.name if cp_org_type else None,
        org_type_other=complainant.org_type_other,
        organization_role=complainant.organization_role,
        organization_phone=complainant.organization_phone,
        address=AddressOut(
            address_id=cp_addr.address_id,
            address_line_1=cp_addr.address_line_1,
            address_line_2=cp_addr.address_line_2,
            city=cp_addr.city,
            state_code=cp_state.code if cp_state else None,
            state_name=cp_state.name if cp_state else None,
            zip_code=cp_addr.zip_code,
            zip_extension=cp_addr.zip_extension,
        ),
        email=complainant.email,
        contact_phone=complainant.contact_phone,
        cell_phone=complainant.cell_phone,
    )

    # --- FAE + address + title + org type ---
    fae = await db.scalar(
        select(FiledAgainstEntity).where(FiledAgainstEntity.complaint_id == complaint_id)
    )
    if not fae:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Complaint is missing filed-against entity data.",
        )
    fae_addr = await db.get(Address, fae.address_id)
    fae_state = await db.get(State, fae_addr.state_id) if fae_addr else None
    fae_title = await db.get(Title, fae.title_id) if fae.title_id else None
    fae_org_type = await db.get(OrganizationType, fae.org_type_id) if fae.org_type_id else None

    fae_out = FaeOut(
        fae_id=fae.fae_id,
        fae_organization_name=fae.fae_organization_name,
        org_type_code=fae_org_type.code if fae_org_type else None,
        org_type_name=fae_org_type.name if fae_org_type else None,
        organization_role=fae.organization_role,
        title_name=fae_title.name if fae_title else None,
        first_name=fae.first_name,
        middle_initial=fae.middle_initial,
        last_name=fae.last_name,
        address=AddressOut(
            address_id=fae_addr.address_id,
            address_line_1=fae_addr.address_line_1,
            address_line_2=fae_addr.address_line_2,
            city=fae_addr.city,
            state_code=fae_state.code if fae_state else None,
            state_name=fae_state.name if fae_state else None,
            zip_code=fae_addr.zip_code,
            zip_extension=fae_addr.zip_extension,
        ),
        contact_email=fae.contact_email,
        phone_number=fae.phone_number,
        cell_phone=fae.cell_phone,
    )

    # --- attachments ---
    att_rows = (await db.scalars(
        select(ComplaintAttachment).where(ComplaintAttachment.complaint_id == complaint_id)
    )).all()
    attachments_out = []
    for a in att_rows:
        at_type = await db.get(AttachmentType, a.attachment_type_id) if a.attachment_type_id else None
        attachments_out.append(AttachmentOut(
            attachment_id=a.attachment_id,
            original_filename=a.original_filename,
            file_extension=a.file_extension,
            mime_type=a.mime_type,
            file_size_bytes=a.file_size_bytes,
            attachment_type_name=at_type.name if at_type else None,
            virus_scan_status=a.virus_scan_status.value if hasattr(a.virus_scan_status, "value") else str(a.virus_scan_status),
            created_at=a.created_at,
        ))

    # --- status history (with status codes + user emails resolved) ---
    history_rows = (await db.scalars(
        select(ComplaintStatusHistory)
        .where(ComplaintStatusHistory.complaint_id == complaint_id)
        .order_by(ComplaintStatusHistory.changed_at.asc())
    )).all()
    history_out = []
    for h in history_rows:
        from_status = await db.get(ComplaintStatus, h.from_status_id) if h.from_status_id else None
        to_status = await db.get(ComplaintStatus, h.to_status_id)
        changed_by = await db.get(User, h.changed_by_user_id) if h.changed_by_user_id else None
        history_out.append(StatusHistoryEntry(
            history_id=h.history_id,
            from_status_code=from_status.code if from_status else None,
            to_status_code=to_status.code,
            changed_by_email=changed_by.email if changed_by else None,
            notes=h.notes,
            changed_at=h.changed_at,
        ))

    return ComplaintDetailResponse(
        complaint_id=complaint.complaint_id,
        tracking_id=complaint.tracking_id,
        status_code=status_row.code,
        status_name=status_row.name,
        complaint_type_code=ct.code if ct else None,
        complaint_type_name=ct.name if ct else None,
        transaction_type_code=tt.code if tt else None,
        transaction_type_name=tt.name if tt else None,
        complaint_description=complaint.complaint_description,
        incident_occurred_date=complaint.incident_occurred_date,
        previous_complaint_tracking_id=complaint.previous_complaint_tracking_id,
        actions_taken_to_resolve=complaint.actions_taken_to_resolve,
        charging_fee_to_conduct_transaction=complaint.charging_fee_to_conduct_transaction,
        consent_to_share_info=complaint.consent_to_share_info,
        guest_email=complaint.guest_email,
        is_guest_submission=complaint.is_guest_submission,
        submission_date=complaint.submission_date,
        created_at=complaint.created_at,
        complainant=complainant_out,
        filed_against_entity=fae_out,
        attachments=attachments_out,
        status_history=history_out,
    )


# =====================================================================
# ACTION
# =====================================================================

@router.post("/admin/complaints/{complaint_id}/action", response_model=ComplaintActionResponse)
async def take_complaint_action(
    payload: ComplaintActionRequest,
    complaint_id: int = Path(..., ge=1),
    user: User = Depends(require_reviewer),
    db: AsyncSession = Depends(get_db),
) -> ComplaintActionResponse:
    complaint = await db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found.",
        )

    current_status = await db.get(ComplaintStatus, complaint.status_id)
    if current_status.code != "RECEIVED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot action a complaint in status '{current_status.code}'. "
                f"Only complaints in 'RECEIVED' status can be actioned."
            ),
        )

    target_code = ACTION_TO_STATUS_CODE[payload.action]
    new_status = await db.scalar(
        select(ComplaintStatus).where(ComplaintStatus.code == target_code)
    )
    if not new_status:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Target status '{target_code}' is not configured.",
        )

    # Update complaint + write history, atomically
    from_status_id = complaint.status_id
    complaint.status_id = new_status.status_id

    history = ComplaintStatusHistory(
        complaint_id=complaint.complaint_id,
        from_status_id=from_status_id,
        to_status_id=new_status.status_id,
        changed_by_user_id=user.user_id,
        notes=payload.notes,
    )
    db.add(history)

    await db.commit()
    await db.refresh(complaint)

    return ComplaintActionResponse(
        complaint_id=complaint.complaint_id,
        tracking_id=complaint.tracking_id,
        new_status_code=new_status.code,
        new_status_name=new_status.name,
        message=f"Complaint moved to '{new_status.name}'.",
    )