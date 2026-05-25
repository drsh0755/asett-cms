from datetime import datetime, timedelta, timezone
from typing import Awaitable, Callable

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    generate_url_token,
    hash_password,
    hash_token,
)
from app.models import EmailVerificationToken, User
from app.schemas.auth import RegisterRequest


# Type alias: a callback that takes a raw token string and sends an email.
# Anything matching this signature works (real email service, fake stub for tests).
SendVerificationEmail = Callable[[User, str], Awaitable[None]]


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(
        self,
        data: RegisterRequest,
        send_verification_email: SendVerificationEmail,
    ) -> User:
        """Register a new user and send them a verification email.

        The user + token + email send are atomic: if the email fails, NO
        database changes are persisted.
        """
        # 1. Check uniqueness
        existing = await self.db.scalar(
            select(User).where(User.email == data.email)
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        # 2. Stage the user (NOT committed yet)
        user = User(
            email=data.email,
            password_hash=hash_password(data.password),
            first_name=data.first_name,
            middle_initial=data.middle_initial,
            last_name=data.last_name,
            phone_number=data.phone_number,
            terms_accepted_at=datetime.now(timezone.utc),
            terms_version="1.0",
            email_verified=False,
            is_active=True,
        )
        self.db.add(user)
        await self.db.flush()  # assigns user.user_id, still inside tx

        # 3. Stage the verification token (NOT committed yet)
        raw_token = generate_url_token()
        token_row = EmailVerificationToken(
            user_id=user.user_id,
            email=user.email,
            token_hash=hash_token(raw_token),
            purpose="registration",
            expires_at=datetime.now(timezone.utc)
            + timedelta(hours=settings.EMAIL_VERIFICATION_EXPIRY_HOURS),
        )
        self.db.add(token_row)
        await self.db.flush()

        # 4. Send the email BEFORE committing. If this throws, get_db()
        #    will roll back the transaction in its except clause and the
        #    user + token rows are never persisted.
        await send_verification_email(user, raw_token)

        # 5. Email was successful — now commit the database changes.
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def verify_email(self, raw_token: str) -> User:
        token_hash = hash_token(raw_token)

        row = await self.db.scalar(
            select(EmailVerificationToken).where(
                EmailVerificationToken.token_hash == token_hash,
                EmailVerificationToken.purpose == "registration",
            )
        )
        if not row:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification token.",
            )
        if row.used_at is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This verification link has already been used.",
            )
        if row.expires_at < datetime.now(timezone.utc).replace(tzinfo=None):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This verification link has expired.",
            )

        user = await self.db.get(User, row.user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        user.email_verified = True
        user.email_verified_at = now
        row.used_at = now

        await self.db.commit()
        await self.db.refresh(user)
        return user
