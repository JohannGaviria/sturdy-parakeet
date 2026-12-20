from typing import cast
from unittest.mock import MagicMock, call

import pytest

from src.modules.auth.model import UserModel
from src.modules.auth.register.errors import (
    UserAlreadyExistsException,
    UserRepositoryException,
)
from src.modules.auth.register.schemas import (
    RegisterRequestSchema,
    RegisterResponseSchema,
)
from src.modules.auth.register.security import PasswordHashSecurity
from src.modules.auth.register.service import register_service
from src.modules.auth.register.uow import RegisterUnitOfWork


class TestRegisterService:
    class TestSuccess:
        async def test_should_return_the_saved_user_response(
            self,
            registration_request: RegisterRequestSchema,
            saved_response: RegisterResponseSchema,
            uow: MagicMock,
            password_hash_security: MagicMock,
            logger: MagicMock,
        ) -> None:
            result = await register_service(
                registration_request,
                cast(RegisterUnitOfWork, uow),
                cast(PasswordHashSecurity, password_hash_security),
            )

            assert result is saved_response

        async def test_should_look_up_the_email_and_hash_the_plain_password(
            self,
            registration_request: RegisterRequestSchema,
            uow: MagicMock,
            password_hash_security: MagicMock,
            logger: MagicMock,
        ) -> None:
            await register_service(
                registration_request,
                cast(RegisterUnitOfWork, uow),
                cast(PasswordHashSecurity, password_hash_security),
            )

            uow.users.find_by_email.assert_awaited_once_with("user@example.com")
            password_hash_security.hash.assert_called_once_with("SecurePass123!")

        async def test_should_save_a_user_with_the_hashed_password_and_default_flags(
            self,
            registration_request: RegisterRequestSchema,
            uow: MagicMock,
            password_hash_security: MagicMock,
            logger: MagicMock,
        ) -> None:
            await register_service(
                registration_request,
                cast(RegisterUnitOfWork, uow),
                cast(PasswordHashSecurity, password_hash_security),
            )

            saved_user = uow.users.save.await_args.args[0]
            assert isinstance(saved_user, UserModel)
            assert saved_user.email == "user@example.com"
            assert saved_user.password_hash == "hashed-password"
            assert saved_user.full_name == "Jane Doe"
            assert saved_user.email_verified is False
            assert saved_user.email_verified_at is None
            assert saved_user.last_login_at is None

        async def test_should_run_inside_the_unit_of_work(
            self,
            registration_request: RegisterRequestSchema,
            uow: MagicMock,
            password_hash_security: MagicMock,
            logger: MagicMock,
        ) -> None:
            await register_service(
                registration_request,
                cast(RegisterUnitOfWork, uow),
                cast(PasswordHashSecurity, password_hash_security),
            )

            uow.__aenter__.assert_awaited_once_with()
            uow.__aexit__.assert_awaited_once_with(None, None, None)

        async def test_should_log_the_success_lifecycle(
            self,
            registration_request: RegisterRequestSchema,
            uow: MagicMock,
            password_hash_security: MagicMock,
            logger: MagicMock,
        ) -> None:
            await register_service(
                registration_request,
                cast(RegisterUnitOfWork, uow),
                cast(PasswordHashSecurity, password_hash_security),
            )

            assert logger.debug.call_args_list == [
                call(
                    "Executing: register user service.",
                    email="user@example.com",
                ),
                call(
                    "User registered successfully.",
                    email="user@example.com",
                ),
                call(
                    "Executed: register user service.",
                    email="user@example.com",
                ),
            ]

    class TestDuplicateUser:
        async def test_should_raise_when_the_email_is_already_registered(
            self,
            registration_request: RegisterRequestSchema,
            uow: MagicMock,
            password_hash_security: MagicMock,
            logger: MagicMock,
        ) -> None:
            uow.users.find_by_email.return_value = MagicMock(spec=UserModel)

            with pytest.raises(UserAlreadyExistsException, match="already exists"):
                await register_service(
                    registration_request,
                    cast(RegisterUnitOfWork, uow),
                    cast(PasswordHashSecurity, password_hash_security),
                )

            logger.info.assert_called_once_with(
                "User already exists.",
                email="user@example.com",
            )
            logger.warning.assert_called_once_with(
                "Business rule violated while registering user.",
                error="User already exists.",
            )

        async def test_should_not_hash_or_save_when_the_user_already_exists(
            self,
            registration_request: RegisterRequestSchema,
            uow: MagicMock,
            password_hash_security: MagicMock,
            logger: MagicMock,
        ) -> None:
            uow.users.find_by_email.return_value = MagicMock(spec=UserModel)

            with pytest.raises(UserAlreadyExistsException):
                await register_service(
                    registration_request,
                    cast(RegisterUnitOfWork, uow),
                    cast(PasswordHashSecurity, password_hash_security),
                )

            password_hash_security.hash.assert_not_called()
            uow.users.save.assert_not_awaited()
            uow.__aexit__.assert_awaited_once()

    class TestRepositoryFailure:
        async def test_should_propagate_a_lookup_error_and_skip_hashing(
            self,
            registration_request: RegisterRequestSchema,
            uow: MagicMock,
            password_hash_security: MagicMock,
            logger: MagicMock,
        ) -> None:
            error = UserRepositoryException("Error while finding a user by email.")
            uow.users.find_by_email.side_effect = error

            with pytest.raises(UserRepositoryException) as exc_info:
                await register_service(
                    registration_request,
                    cast(RegisterUnitOfWork, uow),
                    cast(PasswordHashSecurity, password_hash_security),
                )

            assert exc_info.value is error
            password_hash_security.hash.assert_not_called()
            uow.users.save.assert_not_awaited()
            logger.warning.assert_called_once_with(
                "Business rule violated while registering user.",
                error=str(error),
            )

        async def test_should_propagate_a_save_error(
            self,
            registration_request: RegisterRequestSchema,
            uow: MagicMock,
            password_hash_security: MagicMock,
            logger: MagicMock,
        ) -> None:
            error = UserRepositoryException("Error while saving a user.")
            uow.users.save.side_effect = error

            with pytest.raises(UserRepositoryException) as exc_info:
                await register_service(
                    registration_request,
                    cast(RegisterUnitOfWork, uow),
                    cast(PasswordHashSecurity, password_hash_security),
                )

            assert exc_info.value is error
            password_hash_security.hash.assert_called_once_with("SecurePass123!")
            uow.__aexit__.assert_awaited_once()
