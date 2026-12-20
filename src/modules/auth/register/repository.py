from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.model import UserModel
from src.modules.auth.register.errors import (
    UserAlreadyExistsException,
    UserRepositoryException,
)
from src.modules.auth.register.schemas import RegisterResponseSchema
from src.shared.logging.structlog_logger import StructlogLogger

_logger = StructlogLogger(__name__)


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        """User repository for the register slice.

        Args:
            session (AsyncSession): Session used to run the repository queries.
        """
        self._session = session

    async def save(self, user: UserModel) -> RegisterResponseSchema:
        """Save a user to the current transaction.

        Args:
            user (UserModel): User to save.

        Returns:
            RegisterResponseSchema: The saved user's public data.

        Raises:
            UserAlreadyExistsException: If a user with the same email already exists.
            UserRepositoryException: If the user cannot be saved.
        """
        try:
            self._session.add(user)
            await self._session.flush()
            await self._session.refresh(user)
            return RegisterResponseSchema.model_validate(user)
        except IntegrityError as exc:
            _logger.warning("User already exists while saving a user.")
            raise UserAlreadyExistsException() from exc
        except SQLAlchemyError as exc:
            _logger.error("Error while saving a user.", error=str(exc))
            raise UserRepositoryException("Error while saving a user.") from exc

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
