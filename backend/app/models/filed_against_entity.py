"""
FiledAgainstEntity (FAE): the organization a complaint is filed against.

1:1 with Complaint. Captures:
  - Organization (name, optional type)
  - Point-of-contact person (role, title, name)
  - Address
  - Contact channels (email, phone, optional cell)

Per manual section 4.2.6 / 5.7 (Figures 45 / 70). Required fields per the
manual: organization_name, contact title, first/last name, address, email,
phone. organization_role and middle_initial are optional.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, ForeignKey, SmallInteger, String, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.base import Base


class FiledAgainstEntity(Base):
    __tablename__ = "filed_against_entities"

    fae_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    complaint_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("complaints.complaint_id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    fae_organization_name: Mapped[str] = mapped_column(String(200), nullable=False)
    org_type_id: Mapped[Optional[int]] = mapped_column(
        SmallInteger, ForeignKey("organization_types.org_type_id"), nullable=True
    )

    organization_role: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    title_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("titles.title_id"), nullable=False
    )
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    middle_initial: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)

    address_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("addresses.address_id"), nullable=False
    )

    contact_email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False)
    cell_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.current_timestamp()
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    def __repr__(self) -> str:
        return (
            f"<FiledAgainstEntity id={self.fae_id} "
            f"complaint_id={self.complaint_id} "
            f"org={self.fae_organization_name!r}>"
        )