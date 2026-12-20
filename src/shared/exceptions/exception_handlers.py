from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.shared.exceptions.errors import UnsupportedMediaTypeException
from src.shared.logging.structlog_logger import (
    StructlogLogger,
)
from src.shared.schemas.response_schema import ErrorsResponseSchema

_logger = StructlogLogger(__name__)


def exception_handlers(app: FastAPI) -> None:

    @app.exception_handler(UnsupportedMediaTypeException)
    async def unsupported_media_type_exception_handler(
        request: Request,
        exc: UnsupportedMediaTypeException,
    ) -> JSONResponse:
        _logger.warning(
            "Unsupported media type while processing request.",
            request_method=request.method,
            request_path=request.url.path,
            exception_type=type(exc).__name__,
        )

        return JSONResponse(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            content=jsonable_encoder(
                ErrorsResponseSchema(
                    message="Unsupported media type.",
                    code="UNSUPPORTED_MEDIA_TYPE",
                ),
                exclude_none=True,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def request_validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """Return a consistent 422 response for invalid request data.

        The validation context excludes rejected input values to avoid
        returning sensitive data submitted in the request body.

        Args:
            request (Request): The request object.
            exc (RequestValidationError): The request validation error.

        Returns:
            JSONResponse: The JSON response with validation error details.
        """
        _logger.error(
            "Request validation error occurred while processing request.",
            request_method=request.method,
            request_path=request.url.path,
            exception_type=type(exc).__name__,
            exception_message=str(exc),
        )

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=jsonable_encoder(
                ErrorsResponseSchema(
                    message="The request contains invalid or missing fields.",
                    code="VALIDATION_ERROR",
                    context={
                        "errors": [
                            {
                                "location": error["loc"],
                                "message": error["msg"],
                                "type": error["type"],
                            }
                            for error in exc.errors()
                        ]
                    },
                ),
                exclude_none=True,
            ),
        )

    @app.exception_handler(Exception)
    async def exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """Handle an exception that no specific handler claimed.

        The message is generic on purpose. The text of an unexpected exception
        can carry SQL, connection strings, file paths or upstream payloads, so
        it is logged and never returned to the client.

        There is no debug escape hatch here on purpose: with DEBUG enabled
        FastAPI serves the full traceback itself and this handler is never
        reached, so adding one would be dead code.

        Args:
            request (Request): The request object.
            exc (Exception): The exception.

        Returns:
            JSONResponse: The JSON response with a generic 500 message.
        """
        _logger.error(
            "Unhandled exception while processing request.",
            request_method=request.method,
            request_path=request.url.path,
            exception_type=type(exc).__name__,
            exception_message=str(exc),
            exc_info=True,
        )

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=jsonable_encoder(
                ErrorsResponseSchema(
                    message="An unexpected error occurred while processing the request.",
                    code="INTERNAL_ERROR",
                ),
                exclude_none=True,
            ),
        )
