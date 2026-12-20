from __future__ import annotations

from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.shared.logging.structlog_logger import StructlogLogger

_logger = StructlogLogger(__name__)


class UnitOfWork:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        """UnitOfWork that owns a single SQLAlchemy session.

        Args:
            session_factory (async_sessionmaker[AsyncSession]): Factory for creating SQLAlchemy sessions.
        """
        self._session_factory = session_factory
        self._session: AsyncSession | None = None

    @property
    def session(self) -> AsyncSession:
        if self._session is None:
            _logger.debug("UnitOfWork session not acquired.")
            raise RuntimeError("UnitOfWork is not active. Use 'async with'.")
        return self._session

    async def __aenter__(self) -> Self:
        self._session = self._session_factory()
        _logger.debug("Unit of work session acquired.")
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            if exc_type is None:
                _logger.debug("Committing unit of work.")
                await self.session.commit()
            else:
                _logger.debug("Rolling back unit of work.")
                await self.session.rollback()
        finally:
            await self.session.close()
            _logger.debug("Unit of work session closed.")
            self._reset()

    def _reset(self) -> None:
        self._session = None
