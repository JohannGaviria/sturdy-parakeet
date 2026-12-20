from unittest.mock import MagicMock

import pytest
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from src.modules.auth.register.security import PasswordHashSecurity


class TestPasswordHashSecurity:
    class TestHash:
        def test_should_use_default_argon2_parameters(
            self,
            monkeypatch: pytest.MonkeyPatch,
        ) -> None:
            hasher = MagicMock()
            password_hasher = MagicMock(return_value=hasher)
            monkeypatch.setattr(
                "src.modules.auth.register.security.PasswordHasher",
                password_hasher,
            )

            PasswordHashSecurity()

            password_hasher.assert_called_once_with(3, 65536, 4)

        def test_should_use_custom_argon2_parameters(
            self,
            monkeypatch: pytest.MonkeyPatch,
        ) -> None:
            hasher = MagicMock()
            password_hasher = MagicMock(return_value=hasher)
            monkeypatch.setattr(
                "src.modules.auth.register.security.PasswordHasher",
                password_hasher,
            )

            PasswordHashSecurity(time_cost=1, memory_cost=1024, parallelism=2)

            password_hasher.assert_called_once_with(1, 1024, 2)

        def test_should_hash_password_with_configured_hasher(
            self,
            monkeypatch: pytest.MonkeyPatch,
        ) -> None:
            hasher = MagicMock()
            hasher.hash.return_value = "hashed-password"
            monkeypatch.setattr(
                "src.modules.auth.register.security.PasswordHasher",
                MagicMock(return_value=hasher),
            )
            security = PasswordHashSecurity()

            result = security.hash("plain-password")

            assert result == "hashed-password"
            hasher.hash.assert_called_once_with("plain-password")

        def test_should_generate_verifiable_argon2id_hash(self) -> None:
            security = PasswordHashSecurity(
                time_cost=1, memory_cost=1024, parallelism=2
            )

            hashed = security.hash("SecurePass123!")

            assert hashed != "SecurePass123!"
            assert hashed.startswith("$argon2id$")
            PasswordHasher().verify(hashed, "SecurePass123!")
            with pytest.raises(VerifyMismatchError):
                PasswordHasher().verify(hashed, "WrongPass123!")
