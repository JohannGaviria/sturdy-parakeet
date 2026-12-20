from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from src.modules.auth.register.schemas import (
    RegisterRequestSchema,
    RegisterResponseSchema,
)
from src.modules.auth.register.security import PasswordHashSecurity


@pytest.fixture
def registration_request() -> RegisterRequestSchema:
    return RegisterRequestSchema(
        email="user@example.com",
        password="SecurePass123!",
        full_name="Jane Doe",
    )


@pytest.fixture
def saved_response(
    registration_request: RegisterRequestSchema,
) -> RegisterResponseSchema:
    return RegisterResponseSchema(
        id=uuid4(),
        email=registration_request.email,
        full_name=registration_request.full_name,
        email_verified=False,
        created_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def users_repository(saved_response: RegisterResponseSchema) -> MagicMock:
    users = MagicMock()
    users.find_by_email = AsyncMock(return_value=None)
    users.save = AsyncMock(return_value=saved_response)
    return users


@pytest.fixture
def uow(users_repository: MagicMock) -> MagicMock:
    unit_of_work = MagicMock()
    unit_of_work.users = users_repository
    unit_of_work.__aenter__ = AsyncMock(return_value=unit_of_work)
    unit_of_work.__aexit__ = AsyncMock(return_value=None)
    return unit_of_work


@pytest.fixture
def password_hash_security() -> MagicMock:
    security = MagicMock(spec=PasswordHashSecurity)
    security.hash.return_value = "hashed-password"
    return security


@pytest.fixture
def logger(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    mock_logger = MagicMock()
    monkeypatch.setattr("src.modules.auth.register.service._logger", mock_logger)
    return mock_logger
