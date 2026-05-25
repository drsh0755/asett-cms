from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Parent class for every SQLAlchemy ORM model in the project.

    SQLAlchemy 2.0 uses DeclarativeBase + Mapped[] annotations
    instead of the older declarative_base() + Column() pattern.
    """
    pass
