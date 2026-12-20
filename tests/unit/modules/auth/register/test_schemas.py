import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.modules.auth.register.schemas import RegisterRequestSchema
from src.shared.exceptions.exception_handlers import exception_handlers


class TestSchemas:
    class TestRegisterRequestSchema:
        @pytest.mark.parametrize(
            ("payload", "missing_field"),
            [
                ({"password": "SecurePass123!"}, "email"),
                ({"email": "user@example.com"}, "password"),
            ],
        )
        def test_should_require_email_and_password(
            self,
            payload: dict[str, str],
            missing_field: str,
        ) -> None:
            with pytest.raises(ValidationError) as error:
                RegisterRequestSchema(**payload)

            assert missing_field in error.value.errors()[0]["loc"]

        def test_should_validate_email_format_and_length(self) -> None:
            with pytest.raises(ValidationError):
                RegisterRequestSchema(
                    email="not-an-email",
                    password="SecurePass123!",
                )

            with pytest.raises(ValidationError):
                RegisterRequestSchema(
                    email=f"{'a' * 321}@example.com",
                    password="SecurePass123!",
                )

            assert (
                RegisterRequestSchema.model_json_schema()["properties"]["email"][
                    "maxLength"
                ]
                == 320
            )

        def test_should_strip_and_lowercase_email(self) -> None:
            schema = RegisterRequestSchema(
                email="  USER@Example.COM  ",
                password="SecurePass123!",
            )

            assert schema.email == "user@example.com"

        @pytest.mark.parametrize("password_length", [12, 128])
        def test_should_accept_password_length_boundaries(
            self, password_length: int
        ) -> None:
            schema = RegisterRequestSchema(
                email="user@example.com",
                password="a" * password_length,
            )

            assert len(schema.password.get_secret_value()) == password_length

        @pytest.mark.parametrize("password_length", [11, 129])
        def test_should_reject_password_outside_length_boundaries(
            self,
            password_length: int,
        ) -> None:
            with pytest.raises(ValidationError):
                RegisterRequestSchema(
                    email="user@example.com",
                    password="a" * password_length,
                )

        def test_should_preserve_password_whitespace_and_case(self) -> None:
            password = "  Abcdefghi  "
            schema = RegisterRequestSchema(email="user@example.com", password=password)

            assert schema.password.get_secret_value() == password

        def test_should_allow_missing_full_name(self) -> None:
            schema = RegisterRequestSchema(
                email="user@example.com",
                password="SecurePass123!",
            )

            assert schema.full_name is None

        def test_should_strip_full_name_before_validating_length(self) -> None:
            full_name = f"  {'x' * 150}  "
            schema = RegisterRequestSchema(
                email="user@example.com",
                password="SecurePass123!",
                full_name=full_name,
            )

            assert schema.full_name == "x" * 150

        @pytest.mark.parametrize("full_name", [" a ", "x" * 151])
        def test_should_reject_full_name_outside_trimmed_length_boundaries(
            self,
            full_name: str,
        ) -> None:
            with pytest.raises(ValidationError):
                RegisterRequestSchema(
                    email="user@example.com",
                    password="SecurePass123!",
                    full_name=full_name,
                )


@pytest.mark.parametrize(
    "payload",
    [
        {
            "email": "user@example.com",
            "password": "SecurePass123!",
            "unexpected": "value",
        },
        {"email": [], "password": "SecurePass123!"},
        {"email": "user@example.com", "password": None},
    ],
    ids=["additional-field", "incorrect-type", "null-required-field"],
)
def test_should_return_422_for_invalid_request_fields(
    payload: dict[str, object],
) -> None:
    app = FastAPI()

    @app.post("/register")
    async def register(request: RegisterRequestSchema) -> dict[str, str]:
        return {"email": request.email}

    exception_handlers(app)

    with TestClient(app) as client:
        response = client.post("/register", json=payload)

    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "error"
    assert body["code"] == "VALIDATION_ERROR"
    assert body["context"]["errors"]
    assert "SecurePass123!" not in response.text
    assert all("input" not in error for error in body["context"]["errors"])
