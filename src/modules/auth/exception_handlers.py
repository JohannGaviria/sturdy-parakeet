from fastapi import FastAPI

from src.modules.auth.register.exception_handlers import register_exception_handlers
from src.shared.logging.structlog_logger import (
    StructlogLogger,
)

_logger = StructlogLogger(__name__)


def auth_exception_handlers(app: FastAPI) -> None:
    register_exception_handlers(app)
