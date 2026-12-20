import pytest

from src.modules.auth.model import UserModel
from src.modules.auth.register.repository import UserRepository
from src.modules.auth.register.uow import RegisterUnitOfWork

pytestmark = pytest.mark.db


class TestRegisterUnitOfWork:
    async def test_should_expose_user_repository_when_context_is_active(
        self,
        database,
        clean_users,
    ):
        uow = RegisterUnitOfWork(database.session_factory())

        async with uow:
            assert isinstance(uow.users, UserRepository)
            assert uow.session is not None

    async def test_should_raise_runtime_error_when_repository_accessed_outside_context(
        self,
        database,
    ):
        uow = RegisterUnitOfWork(database.session_factory())

        with pytest.raises(RuntimeError):
            _ = uow.users

    async def test_should_commit_changes_when_context_exits_successfully(
        self,
        database,
        clean_users,
        new_user,
    ):
        uow = RegisterUnitOfWork(database.session_factory())

        async with uow:
            uow.session.add(new_user)
            await uow.session.flush()

        async with database.session() as session:
            persisted = await session.get(UserModel, new_user.id)

        assert persisted is not None
        assert persisted.email == new_user.email

    async def test_should_rollback_changes_when_exception_is_raised(
        self,
        database,
        clean_users,
        new_user,
    ):
        uow = RegisterUnitOfWork(database.session_factory())

        with pytest.raises(ValueError, match="boom"):
            async with uow:
                uow.session.add(new_user)
                await uow.session.flush()
                raise ValueError("boom")

        async with database.session() as session:
            persisted = await session.get(UserModel, new_user.id)

        assert persisted is None

    async def test_should_release_repository_and_session_when_context_exits(
        self,
        database,
        clean_users,
    ):
        uow = RegisterUnitOfWork(database.session_factory())

        async with uow:
            session = uow.session

        assert session.in_transaction() is False
        with pytest.raises(RuntimeError):
            _ = uow.users
        with pytest.raises(RuntimeError):
            _ = uow.session

    async def test_should_start_fresh_repository_and_session_when_reused(
        self,
        database,
        clean_users,
    ):
        uow = RegisterUnitOfWork(database.session_factory())

        async with uow:
            first_session = uow.session
            first_repository = uow.users

        async with uow:
            second_session = uow.session
            second_repository = uow.users

        assert first_session is not second_session
        assert first_repository is not second_repository
