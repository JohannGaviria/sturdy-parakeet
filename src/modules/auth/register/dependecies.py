from src.config import settings
from src.modules.auth.register.security import PasswordHashSecurity
from src.modules.auth.register.uow import RegisterUnitOfWork
from src.shared.database.engine import database


def get_register_uow() -> RegisterUnitOfWork:
    return RegisterUnitOfWork(database.session_factory())


def get_password_hash_security() -> PasswordHashSecurity:
    return PasswordHashSecurity(
        time_cost=settings.ARGON2_TIME_COST,
        memory_cost=settings.ARGON2_MEMORY_COST,
        parallelism=settings.ARGON2_PARALLELISM,
    )
