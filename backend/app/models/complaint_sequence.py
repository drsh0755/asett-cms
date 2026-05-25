"""Complaint tracking ID sequence counter.

One row per calendar year. seq_value is the most recently issued sequence
number for that year. Tracking ID format: CM-YY-NNNNN.

NOTE: Columns are seq_year and seq_value (not year/last_value) because
both 'year' and 'last_value' are reserved words in MySQL 8.0.

Concurrency: use atomic upsert inside the complaint-insert transaction:
    INSERT INTO complaint_sequences (seq_year, seq_value) VALUES (:yy, 1)
    ON DUPLICATE KEY UPDATE seq_value = seq_value + 1;
    SELECT seq_value FROM complaint_sequences WHERE seq_year = :yy;
"""

from datetime import datetime

from sqlalchemy import Integer, SmallInteger, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ComplaintSequence(Base):
    __tablename__ = "complaint_sequences"

    seq_year: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    seq_value: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, nullable=False, server_default="CURRENT_TIMESTAMP"
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP,
        nullable=False,
        server_default="CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
    )