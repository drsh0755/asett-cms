"""
Role and user_roles models.

Matches the existing schema in database/init/01-schema.sql:
  roles(role_id TINYINT UNSIGNED PK, code, name, description, is_active)
  user_roles(user_id, role_id, assigned_at, assigned_by) PK (user_id, role_id)

Roles are static lookup rows (seeded via scripts), not user-managed.
The user_roles association is kept as a Table (not a mapped class) so the
User.roles relationship can use secondary= and avoid an intermediary mapping
object. assigned_by stays in the table definition but isn't surfaced through
the relationship (the showcase doesn't need it; reviewer/admin tools later
can query it directly).
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    ForeignKey,
    SmallInteger,
    String,
    TIMESTAMP,
    Table,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


# Association table for users <-> roles.
# PK: composite (user_id, role_id).
# Mirrors the SQL schema exactly so SQLAlchemy and the live DB agree.
user_roles_table = Table(
    "user_roles",
    Base.metadata,
    Column(
        "user_id",
        BigInteger,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "role_id",
        SmallInteger,  # MySQL TINYINT UNSIGNED has no direct SA type; SmallInteger is the closest portable choice
        ForeignKey("roles.role_id"),
        primary_key=True,
    ),
    Column(
        "assigned_at",
        TIMESTAMP,
        server_default=func.current_timestamp(),
        nullable=False,
    ),
    Column(
        "assigned_by",
        BigInteger,
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
    ),
)


class Role(Base):
    __tablename__ = "roles"

    role_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    users: Mapped[list["User"]] = relationship(
        "User",
        secondary=user_roles_table,
        primaryjoin="Role.role_id == user_roles.c.role_id",
        secondaryjoin="User.user_id == user_roles.c.user_id",
        back_populates="roles",
        lazy="select",
    )

    def __repr__(self) -> str:
        return f"<Role role_id={self.role_id} code={self.code!r}>"