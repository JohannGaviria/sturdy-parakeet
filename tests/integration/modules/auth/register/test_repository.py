import pytest
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.model import UserModel
from src.modules.auth.register.errors import (
    UserAlreadyExistsException,
    UserRepositoryException,
)
from src.modules.auth.register.repository import UserRepository

pytestmark = pytest.mark.db


class TestUserRepository:
    class TestSave:
        async def test_should_save_user(
            self,
            database,
            clean_users,
            new_user,
        ):
            async with database.session() as session:
                repository = UserRepository(session)
                created = await repository.save(new_user)
                await session.commit()

            async with database.session() as session:
                found = await UserRepository(session).find_by_email(new_user.email)

            assert created.id == new_user.id
            assert created.email == new_user.email
            assert created.full_name == new_user.full_name
            assert created.password_hash == new_user.password_hash
            assert found is not None
            assert found.id == new_user.id
            assert found.full_name == new_user.full_name
            assert found.password_hash == new_user.password_hash

        async def test_should_raise_repository_exception_when_save_fails(
            self,
            new_user,
        ):
            repository = UserRepository(AsyncSession())

            with pytest.raises(UserRepositoryException) as exc_info:
                await repository.save(new_user)

            assert isinstance(exc_info.value.__cause__, SQLAlchemyError)

        async def test_should_raise_user_already_exists_when_email_is_duplicated(
            self,
            database,
            clean_users,
            new_user,
        ):
            async with database.session() as session:
                session.add(new_user)
                await session.commit()

            duplicate_user = UserModel(
                email=new_user.email,
                password_hash="another-hashed-password",
                full_name="Another User",
            )

            async with database.session() as session:
                repository = UserRepository(session)
                with pytest.raises(UserAlreadyExistsException) as exc_info:
                    await repository.save(duplicate_user)

            assert isinstance(exc_info.value.__cause__, IntegrityError)

    class TestFindByEmail:
        async def test_should_return_none_when_no_user_has_email(
            self,
            database,
            clean_users,
        ):
            async with database.session() as session:
                found = await UserRepository(session).find_by_email(
                    "missing@example.com"
                )

            assert found is None

        async def test_should_return_user_when_email_matches(
            self,
            database,
            clean_users,
            new_user,
        ):
            async with database.session() as session:
                session.add(new_user)
                await session.commit()

            async with database.session() as session:
                found = await UserRepository(session).find_by_email(new_user.email)

            assert found is not None
            assert found.id == new_user.id
            assert found.full_name == new_user.full_name
            assert found.password_hash == new_user.password_hash
            assert found.email_verified is False

        async def test_should_not_find_user_when_email_case_differs(
            self,
            database,
            clean_users,
            new_user,
        ):
            async with database.session() as session:
                session.add(new_user)
                await session.commit()

            async with database.session() as session:
                found = await UserRepository(session).find_by_email(
                    new_user.email.upper()
                )

            assert found is None

        async def test_should_raise_repository_exception_when_query_fails(self):
            repository = UserRepository(AsyncSession())

            with pytest.raises(UserRepositoryException) as exc_info:
                await repository.find_by_email("missing@example.com")

            assert isinstance(exc_info.value.__cause__, SQLAlchemyError)
