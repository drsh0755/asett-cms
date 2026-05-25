"""
Complainant: the person/organization filing a complaint.

1:1 with Complaint (enforced by UNIQUE on complaint_id). Captures:
  - Personal name (title, first, MI, last)
  - Organization (name, type, role, phone)
  - Address (FK to addresses table)
  - Contact (email, contact phone, optional cell)

Per manual section 4.2.5 / 5.6 (Figures 41 / 66).

Note: the `consent_to_share_info` checkbox lives on Complaint, not here,
because it's a property of THIS submission (whether identifiable info can
be shared with the FAE during investigation), not of the complainant
themselves.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, ForeignKey, SmallInteger, String, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.base import Base


class Complainant(Base):
    __tablename__ = "complainants"

    complainant_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    complaint_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("complaints.complaint_id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    title_id: Mapped[Optional[int]] = mapped_column(
        SmallInteger, ForeignKey("titles.title_id"), nullable=True
    )
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    middle_initial: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)

    organization_name: Mapped[str] = mapped_column(String(200), nullable=False)
    org_type_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("organization_types.org_type_id"), nullable=False
    )
    # Free-text fallback when org_type code is 'OTHER'.
    org_type_other: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    organization_role: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    organization_phone: Mapped[str] = mapped_column(String(20), nullable=False)

    address_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("addresses.address_id"), nullable=False
    )

    email: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_phone: Mapped[str] = mapped_column(String(20), nullable=False)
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
            f"<Complainant id={self.complainant_id} "
            f"complaint_id={self.complaint_id} "
            f"{self.first_name} {self.last_name}>"
        )