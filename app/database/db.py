from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


class Database:
    """Database connection manager for async SQLAlchemy."""

    def __init__(self, *, url: str, echo: bool = False) -> None:
        self._engine: AsyncEngine = create_async_engine(
            url=url,
            echo=echo,
            connect_args={"check_same_thread": False},
        )
        self._session_factory = async_sessionmaker(
            bind=self._engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
            class_=AsyncSession,
        )

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Provide an asynchronous context manager for an SQLAlchemy session."""
        session = self._session_factory()
        try:
            yield session
        except (SQLAlchemyError, DBAPIError):
            await session.rollback()
            raise
        finally:
            await session.close()

    async def close(self) -> None:
        """Release all resources associated with the database engine."""
        await self._engine.dispose()
