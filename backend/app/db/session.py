from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings

# The engine is the long-lived connection pool to MySQL.
# Create once at app startup, reuse for the entire process lifetime.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.APP_DEBUG,             # logs every SQL statement in dev
    pool_pre_ping=True,                  # checks each connection before use
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_recycle=3600,                   # recycle conns hourly (MySQL kills idle conns after 8h)
)

# Session factory: produces short-lived sessions, one per request.
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,              # objects stay usable after commit()
    autoflush=False,                     # we control when SQL fires
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: one DB session per HTTP request.

    Usage in endpoints:
        async def my_endpoint(db: AsyncSession = Depends(get_db)):
            ...

    The session is auto-closed after the request completes.
    On any unhandled exception, the transaction is rolled back.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
