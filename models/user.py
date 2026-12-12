"""Database compatibility exports used by the FastAPI application."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from models.database_models import Base


async def get_db(session_factory: async_sessionmaker[AsyncSession]) -> AsyncGenerator[AsyncSession, None]:
    """Yield a database session for dependency-injected route handlers."""
    async with session_factory() as session:
        yield session


__all__ = ["Base", "get_db"]
