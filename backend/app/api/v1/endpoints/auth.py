from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession


from app.models.user import User

from app.core.config import settings
from app.core.jwt_tokens import create_access_token, create_refresh_token
from app.db.session import get_db
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LoginVerifyMfaRequest,
    LoginVerifyMfaResponse,
    RegisterRequest,
    RegisterResponse,
    VerifyEmailRequest,
    VerifyEmailResponse,
)
from app.services.auth_service import AuthService
from app.services.email_service import EmailService
from app.services.login_service import LoginService
from app.services.mfa_service import MfaService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    email_service = EmailService()

    # Closure: hides email-service plumbing from the service layer.
    async def send_verification_email(user: User, raw_token: str) -> None:
        verification_url = (
            f"{settings.FRONTEND_URL}/verify-email?token={raw_token}"
        )
        await email_service.send_verification_email(
            to_email=user.email,
            first_name=user.first_name,
            verification_url=verification_url,
        )

    auth_service = AuthService(db)
    user = await auth_service.register(payload, send_verification_email)

    return RegisterResponse(
        user_id=user.user_id,
        email=user.email,
        email_verified=user.email_verified,
        message="Account created. Check your email to verify your account.",
    )


@router.post("/verify-email", response_model=VerifyEmailResponse)
async def verify_email(
    payload: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db),
):
    service = AuthService(db)
    user = await service.verify_email(payload.token)
    return VerifyEmailResponse(
        user_id=user.user_id,
        email=user.email,
        email_verified=user.email_verified,
        verified_at=user.email_verified_at,
    )


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Phase 1 of login: verify credentials, send MFA challenge email.

    Returns a `challenge_id` the client must submit (with the code or link
    from the email) to /login/verify-mfa to complete authentication.
    """
    email_service = EmailService()

    # Closure: hides email-service plumbing AND URL-building from the
    # service layer. MfaService never sees FRONTEND_URL or query strings.
    async def send_mfa_email(
        user: User,
        numeric_code: str,
        link_token: str,
        challenge_id: str,
    ) -> None:
        verification_url = (
            f"{settings.FRONTEND_URL}/login/verify-mfa"
            f"?challenge_id={challenge_id}&token={link_token}"
        )
        await email_service.send_mfa_code_email(
            to_email=user.email,
            first_name=user.first_name,
            code=numeric_code,
            verification_url=verification_url,
        )

    # request.client may be None in test contexts; guard against it.
    ip_address = request.client.host if request.client else None

    login_service = LoginService(db)
    challenge_id = await login_service.authenticate(
        payload,
        send_mfa_email,
        ip_address=ip_address,
    )

    return LoginResponse(
        challenge_id=challenge_id,
        expiry_minutes=settings.MFA_CODE_EXPIRY_MINUTES,
        message="Verification code and link sent to your email.",
    )


@router.post("/login/verify-mfa", response_model=LoginVerifyMfaResponse)
async def login_verify_mfa(
    payload: LoginVerifyMfaRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Phase 2 of login: verify the MFA challenge, mint JWTs.

    Accepts EITHER a 6-digit numeric_code OR a link_token (from the email).
    Exactly one of those must be provided. On success, returns access and
    refresh JWTs plus minimal user identity.
    """
    mfa_service = MfaService(db)
    user = await mfa_service.verify_challenge(
        payload.challenge_id,
        numeric_code=payload.numeric_code,
        link_token=payload.link_token,
    )

    # Login is now complete. Update last-login bookkeeping in a separate
    # commit. See the endpoint-level design notes for why this is a
    # separate transaction from MfaService.verify_challenge().
    user.last_login_at = datetime.now(timezone.utc).replace(tzinfo=None)
    user.last_login_ip = request.client.host if request.client else None
    await db.commit()

    # Mint tokens. Pure functions, no DB, no I/O.
    access_token = create_access_token(user_id=user.user_id, email=user.email)
    refresh_token = create_refresh_token(user_id=user.user_id, email=user.email)

    return LoginVerifyMfaResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user_id=user.user_id,
        email=user.email,
    )

