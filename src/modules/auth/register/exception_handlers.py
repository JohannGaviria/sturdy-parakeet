from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from src.modules.auth.register.errors import (
    UserAlreadyExistsException,
    UserRepositoryException,
)
from src.shared.logging.structlog_logger import (
    StructlogLogger,
)
from src.shared.schemas.response_schema import ErrorsResponseSchema

_logger = StructlogLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:

    @app.exception_handler(UserAlreadyExistsException)
    async def user_already_exists_exception_handler(
        request: Request,
        exc: UserAlreadyExistsException,
    ) -> JSONResponse:
        """Exception when a user already exists.

        Args:
            request (Request): The request object.
            exc (UserAlreadyExistsException): The request validation error.

        Returns:
            JSONResponse: The JSON response with validation error details.
        """
        _logger.warning(
            "User already exists exception occurred while processing request.",
            request_method=request.method,
            request_path=request.url.path,
            exception_type=type(exc).__name__,
            exception_message=str(exc),
        )

        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content=jsonable_encoder(
                ErrorsResponseSchema(
                    message="User already exists.",
                    code="EMAIL_ALREADY_IN_USE",
                ),
                exclude_none=True,
            ),
        )

    @app.exception_handler(UserRepositoryException)
    async def user_repository_exception_handler(
        request: Request,
        exc: UserRepositoryException,
    ) -> JSONResponse:
        """Exception when a user repository operation fails.

        Args:
            request (Request): The request object.
            exc (UserRepositoryException): The user repository exception.

        Returns:
            JSONResponse: The JSON response with the error details.
        """
        _logger.error(
            "User repository exception occurred while processing request.",
            request_method=request.method,
            request_path=request.url.path,
            exception_type=type(exc).__name__,
            exception_message=str(exc),
        )

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=jsonable_encoder(
                ErrorsResponseSchema(
                    message="User repository operation failed.",
                    code="USER_REPOSITORY_ERROR",
                ),
                exclude_none=True,
            ),
        )
