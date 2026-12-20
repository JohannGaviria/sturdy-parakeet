from src.modules.auth.model import UserModel
from src.modules.auth.register.errors import UserAlreadyExistsException
from src.modules.auth.register.schemas import (
    RegisterRequestSchema,
    RegisterResponseSchema,
)
from src.modules.auth.register.security import PasswordHashSecurity
from src.modules.auth.register.uow import RegisterUnitOfWork
from src.shared.exceptions.errors import BaseDomainException
from src.shared.logging.structlog_logger import StructlogLogger

_logger = StructlogLogger(__name__)


async def register_service(
    request: RegisterRequestSchema,
    uow: RegisterUnitOfWork,
    password_hash_security: PasswordHashSecurity,
) -> RegisterResponseSchema:
    """Register a new user from the registration request.

    Args:
        request (RegisterRequestSchema): Validated registration data.
        uow (RegisterUnitOfWork): Unit of work that owns the register repository.
        password_hash_security (PasswordHashSecurity): Password hasher.

    Returns:
        RegisterResponseSchema: The created user's public data.

    Raises:
        UserAlreadyExistsException: If a user with the same email already exists.
        UserRepositoryException: If the repository cannot complete an operation.
    """
    _logger.debug("Executing: register user service.", email=request.email)

    try:
        async with uow:
            exists_user = await uow.users.find_by_email(request.email)

            if exists_user:
                _logger.info("User already exists.", email=request.email)
                raise UserAlreadyExistsException()

            user = UserModel(
                email=request.email,
                password_hash=password_hash_security.hash(
                    request.password.get_secret_value()
                ),
                full_name=request.full_name,
                email_verified=False,
            )
            saved_user = await uow.users.save(user)

        _logger.debug("User registered successfully.", email=request.email)
        return saved_user
    except BaseDomainException as exc:
        _logger.warning(
            "Business rule violated while registering user.",
            error=str(exc),
        )
        raise
    finally:
        _logger.debug("Executed: register user service.", email=request.email)
