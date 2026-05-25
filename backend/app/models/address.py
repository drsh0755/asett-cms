"""
Address model. Shared between complainants and filed-against entities.

Each address row tracks USPS validation state (per manual section 4.2.5.1):
- usps_validated: did we successfully verify with USPS?
- usps_correction_offered: did USPS suggest a different version?
- usps_correction_accepted: did the user accept USPS's suggestion?
- original_*: the user's original entry, preserved when they accept a correction.

For the showcase we accept addresses as-entered and set usps_validated=FALSE.
Real USPS integration slots in later without schema changes.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    CHAR,
    ForeignKey,
    SmallInteger,
    String,
    TIMESTAMP,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.base import Base


class Address(Base):
    __tablename__ = "addresses"

    address_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    address_line_1: Mapped[str] = mapped_column(String(255), nullable=False)
    address_line_2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("states.state_id"), nullable=False
    )
    zip_code: Mapped[str] = mapped_column(String(10), nullable=False)
    zip_extension: Mapped[Optional[str]] = mapped_column(String(4), nullable=True)
    country: Mapped[str] = mapped_column(CHAR(2), default="US")

    usps_validated: Mapped[bool] = mapped_column(Boolean, default=False)
    usps_validated_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)
    usps_correction_offered: Mapped[bool] = mapped_column(Boolean, default=False)
    usps_correction_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    original_line_1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    original_line_2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    original_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    original_zip: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.current_timestamp()
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    def __repr__(self) -> str:
        return f"<Address id={self.address_id} {self.city}, state_id={self.state_id}>"