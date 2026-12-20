from fastapi import APIRouter, Depends, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from src.modules.auth.register.dependecies import (
    get_password_hash_security,
    get_register_uow,
)
from src.modules.auth.register.schemas import (
    RegisterRequestSchema,
    RegisterResponseSchema,
)
from src.modules.auth.register.security import PasswordHashSecurity
from src.modules.auth.register.service import register_service
from src.modules.auth.register.uow import RegisterUnitOfWork
from src.shared.schemas.response_schema import (
    ErrorsResponseSchema,
    SuccessResponseSchema,
)

router = APIRouter()


@router.post(
    path="/register",
    summary="Register a new user account.",
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_201_CREATED: {
            "model": SuccessResponseSchema[RegisterResponseSchema],
            "description": "User account successfully registered.",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErrorsResponseSchema,
            "description": "Request validation failed due to missing or invalid fields.",
        },
        status.HTTP_409_CONFLICT: {
            "model": ErrorsResponseSchema,
            "description": "User already exists.",
        },
        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: {
            "model": ErrorsResponseSchema,
            "description": "Unsupported media type.",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErrorsResponseSchema,
            "description": "Request validation failed due to missing or invalid fields.",
        },
        status.HTTP_500_INTERNAL_SERVER_ERROR: {
            "model": ErrorsResponseSchema,
            "description": "Internal server error.",
        },
    },
)
async def register(
    request: RegisterRequestSchema,
    uow: RegisterUnitOfWork = Depends(get_register_uow),
    password_hash_security: PasswordHashSecurity = Depends(get_password_hash_security),
) -> JSONResponse:
    """Register a new user account.

    This endpoint allows users to register a new account by providing their email and password.

    Args:
        request (RegisterRequestSchema): The request schema containing the user's email and password.
        uow (RegisterUnitOfWork): The unit of work for registering a new user.
        password_hash_security (PasswordHashSecurity): The password hash security service.

    Returns:
        JSONResponse: A JSON response containing a success message and the registered user's information.
    """
    user = await register_service(request, uow, password_hash_security)
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content=jsonable_encoder(
            SuccessResponseSchema(
                message="User account successfully registered.",
                data=RegisterResponseSchema.model_validate(user),
            ),
        ),
    )
