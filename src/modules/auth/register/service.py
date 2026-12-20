from src.modules.auth.register.errors import UserAlreadyExistsException
from src.modules.auth.register.schemas import RegisterRequestSchema
from src.modules.auth.register.security import PasswordHashSecurity
from src.modules.auth.register.uow import RegisterUnitOfWork
from src.shared.exceptions.errors import BaseDomainException
from src.shared.logging.structlog_logger import StructlogLogger

_logger = StructlogLogger(__name__)


async def register_service(
    request: RegisterRequestSchema,
    uow: RegisterUnitOfWork,
    password_hash_security: PasswordHashSecurity,
) -> None:
    _logger.debug("Executing: register user service.", email=request.email)

    try:
        async with uow:
            exists_user = await uow.users.find_by_email(request.email)

            if exists_user:
                _logger.info("User already exists.", email=request.email)
                raise UserAlreadyExistsException()

            password_hash_security.hash(request.password.get_secret_value())

    except BaseDomainException as exc:
        _logger.warning(
            "Business rule violated while registering user.",
            error=str(exc),
        )
        raise
    finally:
        _logger.debug("Executed: register user service.", email=request.email)
