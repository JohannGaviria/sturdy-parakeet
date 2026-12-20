from __future__ import annotations

from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.modules.auth.register.repository import UserRepository
from src.shared.database.uow import UnitOfWork
from src.shared.logging.structlog_logger import StructlogLogger

_logger = StructlogLogger(__name__)


class RegisterUnitOfWork(UnitOfWork):
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        """UnitOfWork for the register slice.

        Args:
            session_factory (async_sessionmaker[AsyncSession]): Factory for creating SQLAlchemy sessions.
        """
        super().__init__(session_factory)
        self._users: UserRepository | None = None

    @property
    def users(self) -> UserRepository:
        if self._users is None:
            _logger.debug("Register user repository not acquired.")
            raise RuntimeError("RegisterUnitOfWork is not active. Use 'async with'.")
        return self._users

    async def __aenter__(self) -> Self:
        await super().__aenter__()
        self._users = UserRepository(self.session)
        _logger.debug("Register user repository acquired.")
        return self

    def _reset(self) -> None:
        _logger.debug("Register user repository released.")
        self._users = None
        super()._reset()
