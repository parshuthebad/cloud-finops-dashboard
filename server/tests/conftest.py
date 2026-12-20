import pytest

from app.core.database import engine


@pytest.fixture(autouse=True)
async def reset_database_pool():
    await engine.dispose(close=True)
    yield
    await engine.dispose(close=True)
