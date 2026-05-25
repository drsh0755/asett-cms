"""Guest verification endpoints.

The guest flow lets an unregistered user verify their email and then file
a complaint, without creating an account. Two endpoints:

  POST /api/v1/guest/start-verification
    Public. Accepts an email. Emails a 6-digit code. Returns the
    verification_id the client needs for the verify step.

  POST /api/v1/guest/verify-code
    Public. Accepts {verification_id, code}. On success returns a guest
    session JWT the client uses for subsequent guest endpoints
    (attachment upload, complaint submit — added in next phase).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.config import settings
from app.core.jwt_tokens import create_guest_token
from app.schemas.guest import (
    StartGuestVerificationRequest,
    StartGuestVerificationResponse,
    VerifyGuestCodeRequest,
    VerifyGuestCodeResponse,
)
from app.services.email_service import EmailService
from app.services.guest_verification_service import GuestVerificationService

router = APIRouter(prefix="/guest", tags=["guest"])


@router.post(
    "/start-verification",
    response_model=StartGuestVerificationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def start_verification(
    payload: StartGuestVerificationRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Begin guest verification by emailing a 6-digit code."""
    email_service = EmailService()

    # Closure hides email-service plumbing from the service layer.
    async def send_guest_email(to_email: str, code: str) -> None:
        await email_service.send_guest_verification_email(
            to_email=to_email,
            code=code,
        )

    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    service = GuestVerificationService(db)
    verification = await service.start_verification(
        email=payload.email,
        send_email=send_guest_email,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    return StartGuestVerificationResponse(
        verification_id=verification.verification_id,
        expiry_minutes=settings.GUEST_VERIFICATION_EXPIRY_MINUTES,
        message="Verification code sent to your email.",
    )


@router.post(
    "/verify-code",
    response_model=VerifyGuestCodeResponse,
)
async def verify_code(
    payload: VerifyGuestCodeRequest,
    db: AsyncSession = Depends(get_db),
):
    """Verify the code and issue a guest session JWT."""
    service = GuestVerificationService(db)
    verification = await service.verify_code(
        verification_id=payload.verification_id,
        code=payload.code,
    )

    session_token = create_guest_token(
        verification_id=verification.verification_id,
        email=verification.email,
    )

    return VerifyGuestCodeResponse(
        session_token=session_token,
        token_type="bearer",
        expires_in_minutes=settings.JWT_GUEST_EXPIRES_MINUTES,
        email=verification.email,
    )