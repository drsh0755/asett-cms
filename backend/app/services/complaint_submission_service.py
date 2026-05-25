"""Submit a guest complaint atomically.

One transaction. Either all of this happens or none of it does:
  1. Allocate tracking_id from complaint_sequences (upsert + increment).
  2. Insert addresses (complainant, FAE).
  3. Insert complaints row.
  4. Insert complainants row.
  5. Insert filed_against_entities row.
  6. Validate guest's staged_attachment_ids belong to this verification.
  7. Promote staged rows -> complaint_attachments. Delete staged rows.
  8. Insert complaint_status_history initial RECEIVED entry.

The on-disk staged files stay where they are — the storage_path on the new
complaint_attachments row points to the same location. No file moves.
"""

from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Address,
    Complainant,
    Complaint,
    ComplaintAttachment,
    ComplaintStatus,
    ComplaintStatusHistory,
    FiledAgainstEntity,
    GuestStagedAttachment,
    GuestVerification,
    StorageProvider,
    VirusScanStatus,
)
from app.schemas.complaints import ComplaintSubmitRequest


async def _next_tracking_id(db: AsyncSession) -> str:
    """Allocate the next CM-YY-NNNNN tracking ID inside the current txn.

    Uses MySQL's atomic INSERT ... ON DUPLICATE KEY UPDATE so first-of-year
    and subsequent inserts take the same path. The UPDATE sets seq_value to
    LAST_INSERT_ID(seq_value + 1) so we can read back the new value with
    a follow-up SELECT in the same connection.
    """
    yy_full = datetime.now(timezone.utc).year
    yy_short = yy_full % 100

    await db.execute(
        text(
            "INSERT INTO complaint_sequences (seq_year, seq_value) "
            "VALUES (:y, LAST_INSERT_ID(1)) "
            "ON DUPLICATE KEY UPDATE seq_value = LAST_INSERT_ID(seq_value + 1)"
        ),
        {"y": yy_full},
    )
    result = await db.execute(text("SELECT LAST_INSERT_ID()"))
    new_value = result.scalar_one()
    return f"CM-{yy_short:02d}-{new_value:05d}"


async def submit_complaint(
    db: AsyncSession,
    guest: GuestVerification,
    payload: ComplaintSubmitRequest,
) -> Complaint:
    # ---- Look up the RECEIVED status id ----
    received = await db.scalar(
        select(ComplaintStatus).where(ComplaintStatus.code == "RECEIVED")
    )
    if not received:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="RECEIVED status not configured.",
        )

    # ---- Validate staged attachments belong to this guest ----
    if payload.staged_attachment_ids:
        staged_rows = (
            await db.scalars(
                select(GuestStagedAttachment).where(
                    GuestStagedAttachment.staged_attachment_id.in_(
                        payload.staged_attachment_ids
                    ),
                    GuestStagedAttachment.verification_id == guest.verification_id,
                )
            )
        ).all()
        if len(staged_rows) != len(payload.staged_attachment_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more staged attachments are invalid or do not belong to this session.",
            )
    else:
        staged_rows = []

    # ---- Allocate tracking id ----
    tracking_id = await _next_tracking_id(db)

    # ---- Insert addresses ----
    complainant_addr = Address(**payload.complainant.address.model_dump())
    fae_addr = Address(**payload.filed_against_entity.address.model_dump())
    db.add(complainant_addr)
    db.add(fae_addr)
    await db.flush()  # assigns address_id

    # ---- Insert complaint ----
    cd = payload.complaint
    complaint = Complaint(
        tracking_id=tracking_id,
        guest_verification_id=guest.verification_id,
        guest_email=guest.email,
        is_guest_submission=True,
        complaint_type_id=cd.complaint_type_id,
        transaction_type_id=cd.transaction_type_id,
        complaint_description=cd.complaint_description,
        incident_occurred_date=cd.incident_occurred_date,
        previous_complaint_tracking_id=cd.previous_complaint_tracking_id,
        actions_taken_to_resolve=cd.actions_taken_to_resolve,
        charging_fee_to_conduct_transaction=cd.charging_fee_to_conduct_transaction,
        consent_to_share_info=cd.consent_to_share_info,
        status_id=received.status_id,
        current_step=99,  # showcase: submitted in one shot
        submission_date=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(complaint)
    await db.flush()  # assigns complaint_id

    # ---- Insert complainant ----
    cp = payload.complainant
    complainant = Complainant(
        complaint_id=complaint.complaint_id,
        title_id=cp.title_id,
        first_name=cp.first_name,
        middle_initial=cp.middle_initial,
        last_name=cp.last_name,
        organization_name=cp.organization_name,
        org_type_id=cp.org_type_id,
        org_type_other=cp.org_type_other,
        organization_role=cp.organization_role,
        organization_phone=cp.organization_phone,
        address_id=complainant_addr.address_id,
        email=cp.email,
        contact_phone=cp.contact_phone,
        cell_phone=cp.cell_phone,
    )
    db.add(complainant)

    # ---- Insert filed-against entity ----
    fae = payload.filed_against_entity
    fae_row = FiledAgainstEntity(
        complaint_id=complaint.complaint_id,
        fae_organization_name=fae.fae_organization_name,
        org_type_id=fae.org_type_id,
        organization_role=fae.organization_role,
        title_id=fae.title_id,
        first_name=fae.first_name,
        middle_initial=fae.middle_initial,
        last_name=fae.last_name,
        address_id=fae_addr.address_id,
        contact_email=fae.contact_email,
        phone_number=fae.phone_number,
        cell_phone=fae.cell_phone,
    )
    db.add(fae_row)

    # ---- Promote staged attachments ----
    for s in staged_rows:
        ca = ComplaintAttachment(
            complaint_id=complaint.complaint_id,
            attachment_type_id=s.attachment_type_id or 8,  # 8 = "Other" fallback
            original_filename=s.original_filename,
            stored_filename=s.stored_filename,
            storage_path=s.storage_key,
            storage_provider=StorageProvider.LOCAL,
            file_size_bytes=s.file_size_bytes,
            mime_type=s.mime_type,
            file_extension=s.file_extension,
            file_hash_sha256=s.sha256_hex,
            uploaded_guest_email=guest.email,
            virus_scan_status=VirusScanStatus.SKIPPED,
        )
        db.add(ca)

    # ---- Delete staged rows (files stay on disk; complaint_attachments owns them now) ----
    if staged_rows:
        await db.execute(
            delete(GuestStagedAttachment).where(
                GuestStagedAttachment.staged_attachment_id.in_(
                    [s.staged_attachment_id for s in staged_rows]
                )
            )
        )

    # ---- Status history ----
    history = ComplaintStatusHistory(
        complaint_id=complaint.complaint_id,
        from_status_id=None,
        to_status_id=received.status_id,
        notes="Guest complaint submitted.",
    )
    db.add(history)

    await db.commit()
    await db.refresh(complaint)
    return complaint