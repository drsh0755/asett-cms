from datetime import date, datetime
from typing import Optional
from typing import TYPE_CHECKING


from sqlalchemy import BigInteger, Boolean, Date, ForeignKey, String, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy.orm import Mapped, mapped_column, relationship


from app.db.base import Base

if TYPE_CHECKING:
    from app.models.role import Role


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    email_verified_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)

    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    password_changed_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.current_timestamp())
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False)

    title_id: Mapped[Optional[int]] = mapped_column(ForeignKey("titles.title_id"), nullable=True)
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    middle_initial: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    phone_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    cell_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_locked: Mapped[bool] = mapped_column(Boolean, default=False)
    locked_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    locked_until: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)
    failed_login_count: Mapped[int] = mapped_column(default=0)

    mfa_required: Mapped[bool] = mapped_column(Boolean, default=True)

    terms_accepted_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)
    terms_version: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    last_login_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)
    last_login_ip: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)

    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=func.current_timestamp())
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)
    
    roles: Mapped[list["Role"]] = relationship(
        "Role",
        secondary="user_roles",
        primaryjoin="User.user_id == user_roles.c.user_id",
        secondaryjoin="Role.role_id == user_roles.c.role_id",
        back_populates="users",
        lazy="select",
    )