from pathlib import Path

from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from pydantic import EmailStr

from app.core.config import settings

# Path to the templates folder, resolved relative to this file
TEMPLATE_FOLDER = Path(__file__).parent.parent / "email_templates"


def _build_mail_config() -> ConnectionConfig:
    """Build the fastapi-mail config from settings.

    Built as a function (not module-level) so tests can patch settings
    and so it always reflects the current config.
    """
    return ConnectionConfig(
        MAIL_USERNAME=settings.SMTP_USER or "",
        MAIL_PASSWORD=settings.SMTP_PASSWORD or "",
        MAIL_FROM=settings.SMTP_FROM_EMAIL,
        MAIL_FROM_NAME=settings.SMTP_FROM_NAME,
        MAIL_PORT=settings.SMTP_PORT,
        MAIL_SERVER=settings.SMTP_HOST,
        MAIL_STARTTLS=settings.SMTP_USE_TLS,
        MAIL_SSL_TLS=False,
        USE_CREDENTIALS=bool(settings.SMTP_USER),
        VALIDATE_CERTS=settings.SMTP_USE_TLS,
        TEMPLATE_FOLDER=TEMPLATE_FOLDER,
    )


class EmailService:
    """Sends transactional emails (verification, MFA codes, password reset)."""

    def __init__(self):
        self._fm = FastMail(_build_mail_config())

    async def send_verification_email(
        self,
        to_email: EmailStr,
        first_name: str,
        verification_url: str,
    ) -> None:
        """Send an email-verification link to a newly registered user."""
        message = MessageSchema(
            subject="Verify your ASETT account",
            recipients=[to_email],
            template_body={
                "first_name": first_name,
                "verification_url": verification_url,
                "app_name": settings.APP_NAME,
                "expiry_hours": settings.EMAIL_VERIFICATION_EXPIRY_HOURS,
            },
            subtype=MessageType.html,
        )
        await self._fm.send_message(message, template_name="verify_email.html")

    async def send_mfa_code_email(
        self,
        to_email: EmailStr,
        first_name: str,
        code: str,
        verification_url: str,
    ) -> None:
        """Send a login MFA challenge: 6-digit code AND verification link.

        Both methods verify the same challenge. The recipient can use either.
        verification_url should include the challenge_id and link_token as
        query params (the endpoint builds it, not this method).
        """
        message = MessageSchema(
            subject="Your ASETT verification code",
            recipients=[to_email],
            template_body={
                "first_name": first_name,
                "code": code,
                "verification_url": verification_url,
                "app_name": settings.APP_NAME,
                "expiry_minutes": settings.MFA_CODE_EXPIRY_MINUTES,
            },
            subtype=MessageType.html,
        )
        await self._fm.send_message(message, template_name="mfa_code.html")

    async def send_guest_verification_email(
        self,
        to_email: EmailStr,
        code: str,
    ) -> None:
        """Send a 6-digit verification code to a guest filing a complaint.

        Unlike the registered-user MFA flow:
          - No first_name (guest hasn't filled out the complaint yet)
          - No verification link (guest flow is code-only per design)
        """
        message = MessageSchema(
            subject="Your ASETT guest verification code",
            recipients=[to_email],
            template_body={
                "code": code,
                "app_name": settings.APP_NAME,
                "expiry_minutes": settings.GUEST_VERIFICATION_EXPIRY_MINUTES,
            },
            subtype=MessageType.html,
        )
        await self._fm.send_message(
            message, template_name="guest_verification.html"
        )