from fastapi import Request

from src.config import settings
from src.modules.auth.register.security import PasswordHashSecurity
from src.modules.auth.register.uow import RegisterUnitOfWork
from src.shared.database.engine import database
from src.shared.exceptions.errors import UnsupportedMediaTypeException


def get_register_uow() -> RegisterUnitOfWork:
    return RegisterUnitOfWork(database.session_factory())


def get_password_hash_security() -> PasswordHashSecurity:
    return PasswordHashSecurity(
        time_cost=settings.ARGON2_TIME_COST,
        memory_cost=settings.ARGON2_MEMORY_COST,
        parallelism=settings.ARGON2_PARALLELISM,
    )


def require_application_json(request: Request) -> None:
    content_type = request.headers.get("content-type", "")
    if "application/json" not in content_type.lower():
        raise UnsupportedMediaTypeException()
