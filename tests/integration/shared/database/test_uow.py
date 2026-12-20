import pytest
from sqlalchemy import text

from src.modules.auth.model import UserModel
from src.shared.database.uow import UnitOfWork

pytestmark = pytest.mark.db


class TestUnitOfWork:
    async def test_should_expose_session_when_context_is_active(
        self,
        database,
        clean_users,
    ):
        uow = UnitOfWork(database.session_factory())

        async with uow:
            result = await uow.session.execute(text("SELECT 1"))
            assert result.scalar() == 1

    async def test_should_commit_changes_when_context_exits_successfully(
        self,
        database,
        clean_users,
        new_user,
    ):
        uow = UnitOfWork(database.session_factory())

        async with uow:
            uow.session.add(new_user)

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
        uow = UnitOfWork(database.session_factory())

        with pytest.raises(ValueError, match="boom"):
            async with uow:
                uow.session.add(new_user)
                await uow.session.flush()
                raise ValueError("boom")

        async with database.session() as session:
            persisted = await session.get(UserModel, new_user.id)

        assert persisted is None

    async def test_should_end_transaction_and_release_session_when_context_exits(
        self,
        database,
        clean_users,
    ):
        uow = UnitOfWork(database.session_factory())

        async with uow:
            session = uow.session

        assert session.in_transaction() is False
        with pytest.raises(RuntimeError):
            _ = uow.session

    async def test_should_raise_runtime_error_when_session_accessed_outside_context(
        self,
        database,
    ):
        uow = UnitOfWork(database.session_factory())

        with pytest.raises(RuntimeError):
            _ = uow.session

    async def test_should_start_fresh_session_when_reused(
        self,
        database,
        clean_users,
    ):
        uow = UnitOfWork(database.session_factory())

        async with uow:
            first_session = uow.session

        async with uow:
            second_session = uow.session

        assert first_session is not second_session
