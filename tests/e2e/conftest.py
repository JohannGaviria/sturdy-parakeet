from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select

from src.main import app
from src.modules.auth.model import UserModel
from src.shared.database.engine import database


@pytest.fixture(scope="session")
def apply_migrations() -> None:
    alembic_ini = Path(__file__).resolve().parents[2] / "alembic.ini"
    command.upgrade(Config(str(alembic_ini)), "head")


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """Provide an HTTP client bound to the ASGI app, lifespan included.

    `ASGITransport` on its own does not run the ASGI lifespan, so the manager
    is what makes startup and shutdown actually execute and the backing
    services get connected.

    Yields:
        AsyncClient: A client whose requests run through the full application.
    """
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as http_client:
            yield http_client


@pytest.fixture
async def clean_users(
    apply_migrations: None, client: AsyncClient
) -> AsyncIterator[None]:
    async with database.session() as session:
        await session.execute(delete(UserModel))
        await session.commit()

    yield

    async with database.session() as session:
        await session.execute(delete(UserModel))
        await session.commit()


@pytest.fixture
def find_user_by_email(
    client: AsyncClient,
) -> Callable[[str], Awaitable[dict[str, Any] | None]]:
    async def _find(email: str) -> dict[str, Any] | None:
        async with database.session() as session:
            result = await session.execute(
                select(UserModel).where(UserModel.email == email)
            )
            user = result.scalar_one_or_none()
            if user is None:
                return None
            return {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "password_hash": user.password_hash,
                "email_verified": user.email_verified,
            }

    return _find


@pytest.fixture
def count_users(client: AsyncClient) -> Callable[[], Awaitable[int]]:
    async def _count() -> int:
        async with database.session() as session:
            result = await session.execute(select(func.count()).select_from(UserModel))
            return int(result.scalar_one())

    return _count
