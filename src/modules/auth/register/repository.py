from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.model import UserModel
from src.modules.auth.register.errors import UserRepositoryException
from src.shared.logging.structlog_logger import StructlogLogger

_logger = StructlogLogger(__name__)


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        """User repository for the register slice.

        Args:
            session (AsyncSession): Session used to run the repository queries.
        """
        self._session = session

    async def find_by_email(self, email: str) -> UserModel | None:
        """Find a user by their email address.

        Args:
            email (str): Email address to search for.

        Returns:
            UserModel | None: The matching user, or None when there is no match.

        Raises:
            UserRepositoryException: If the query cannot be executed.
        """
        try:
            result = await self._session.execute(
                select(UserModel).where(UserModel.email == email)
            )
            return result.scalar_one_or_none()
        except SQLAlchemyError as exc:
            _logger.error("Error while finding a user by email.", error=str(exc))
            raise UserRepositoryException(
                "Error while finding a user by email."
            ) from exc
