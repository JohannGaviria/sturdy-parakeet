from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import delete

from src.modules.auth.model import UserModel
from src.shared.database.engine import Database


@pytest.fixture(scope="session")
def apply_migrations() -> None:
    alembic_ini = Path(__file__).resolve().parents[2] / "alembic.ini"
    command.upgrade(Config(str(alembic_ini)), "head")


@pytest.fixture
async def database(apply_migrations: None) -> AsyncIterator[Database]:
    db = Database()
    db.connect()
    yield db
    await db.disconnect()


@pytest.fixture
def new_user() -> UserModel:
    return UserModel(
        email=f"{uuid4()}@example.com",
        full_name="Integration User",
        password_hash="hashed-password",
    )


@pytest.fixture
async def clean_users(database: Database) -> AsyncIterator[None]:
    async with database.session() as session:
        await session.execute(delete(UserModel))
        await session.commit()

    yield

    async with database.session() as session:
        await session.execute(delete(UserModel))
        await session.commit()
