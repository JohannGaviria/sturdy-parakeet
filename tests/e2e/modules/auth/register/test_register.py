import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any
from uuid import UUID

import pytest
from argon2 import PasswordHasher
from httpx import AsyncClient, Response

pytestmark = [pytest.mark.e2e, pytest.mark.db]

REGISTER_URL = "/api/v1/auth/register"
PASSWORD = "SecurePass123!"


class TestRegister:
    async def test_should_create_a_user_and_return_its_public_data(
        self,
        client: AsyncClient,
        clean_users: None,
        find_user_by_email: Callable[[str], Awaitable[dict[str, Any] | None]],
    ) -> None:
        payload = {
            "email": "  USER@Example.COM  ",
            "password": PASSWORD,
            "full_name": "  Jane Doe  ",
        }

        response = await client.post(REGISTER_URL, json=payload)

        assert response.status_code == 201
        body = response.json()
        assert body["status"] == "success"
        assert body["message"] == "User account successfully registered."
        data = body["data"]
        assert UUID(data["id"])
        assert data["email"] == "user@example.com"
        assert data["full_name"] == "Jane Doe"
        assert data["email_verified"] is False
        created_at = datetime.fromisoformat(data["created_at"].replace("Z", "+00:00"))
        assert created_at.tzinfo is not None
        assert PASSWORD not in response.text

        stored_user = await find_user_by_email("user@example.com")
        assert stored_user is not None
        assert str(stored_user["id"]) == data["id"]
        assert stored_user["full_name"] == "Jane Doe"
        assert stored_user["email_verified"] is False
        assert stored_user["password_hash"] != PASSWORD
        PasswordHasher().verify(stored_user["password_hash"], PASSWORD)

    async def test_should_reject_duplicate_email_without_creating_a_second_user(
        self,
        client: AsyncClient,
        clean_users: None,
        count_users: Callable[[], Awaitable[int]],
    ) -> None:
        payload = {"email": "duplicate@example.com", "password": PASSWORD}

        first_response = await client.post(REGISTER_URL, json=payload)
        second_response = await client.post(
            REGISTER_URL,
            json={**payload, "full_name": "Another Name"},
        )

        assert first_response.status_code == 201
        assert second_response.status_code == 409
        body = second_response.json()
        assert body["status"] == "error"
        assert body["message"] == "User already exists."
        assert body["code"] == "EMAIL_ALREADY_IN_USE"
        assert await count_users() == 1

    async def test_should_return_one_201_and_one_409_for_simultaneous_registrations(
        self,
        client: AsyncClient,
        clean_users: None,
        count_users: Callable[[], Awaitable[int]],
    ) -> None:
        payload = {"email": "concurrent@example.com", "password": PASSWORD}
        barrier = asyncio.Barrier(2)

        async def register() -> Response:
            await barrier.wait()
            return await client.post(REGISTER_URL, json=payload)

        responses = await asyncio.wait_for(
            asyncio.gather(register(), register()),
            timeout=30,
        )

        assert sorted(response.status_code for response in responses) == [201, 409]
        conflict = next(
            response for response in responses if response.status_code == 409
        )
        body = conflict.json()
        assert body["status"] == "error"
        assert body["code"] == "EMAIL_ALREADY_IN_USE"
        assert await count_users() == 1

    @pytest.mark.parametrize(
        ("payload", "field"),
        [
            ({"password": PASSWORD}, "email"),
            ({"email": "user@example.com"}, "password"),
            ({"email": "not-an-email", "password": PASSWORD}, "email"),
            ({"email": "user@example.com", "password": "short"}, "password"),
            (
                {
                    "email": "user@example.com",
                    "password": PASSWORD,
                    "unexpected": "value",
                },
                "unexpected",
            ),
        ],
        ids=[
            "missing-email",
            "missing-password",
            "invalid-email",
            "short-password",
            "extra-field",
        ],
    )
    async def test_should_reject_invalid_payload_without_persisting_a_user(
        self,
        client: AsyncClient,
        clean_users: None,
        count_users: Callable[[], Awaitable[int]],
        payload: dict[str, str],
        field: str,
    ) -> None:
        response = await client.post(REGISTER_URL, json=payload)

        assert response.status_code == 422
        body = response.json()
        assert body["status"] == "error"
        assert body["code"] == "VALIDATION_ERROR"
        assert body["context"]["errors"]
        assert any(field in error["location"] for error in body["context"]["errors"])
        assert PASSWORD not in response.text
        assert await count_users() == 0

    async def test_should_allow_registration_without_full_name(
        self,
        client: AsyncClient,
        clean_users: None,
        find_user_by_email: Callable[[str], Awaitable[dict[str, Any] | None]],
    ) -> None:
        response = await client.post(
            REGISTER_URL,
            json={"email": "no-name@example.com", "password": PASSWORD},
        )

        assert response.status_code == 201
        assert response.json()["data"]["full_name"] is None
        stored_user = await find_user_by_email("no-name@example.com")
        assert stored_user is not None
        assert stored_user["full_name"] is None
