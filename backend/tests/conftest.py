"""pytest fixtures（共用測試基礎設施）。

T1.3 已落地完整 DB 隔離骨架（test_engine + db_session + client_with_db），
原 T2.5 預留位置。每個測試 function 都會拿到一個乾淨的 in-memory SQLite。
"""

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, create_engine_with_pragma, get_db
from app.main import app


# ---------------------------------------------------------------------------
# 基本 client（不接 DB，T1.2 用，留著給 health 等不碰 DB 的測試）
# ---------------------------------------------------------------------------
@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """In-process async HTTP client，直接對 ASGI app 發 request。"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ---------------------------------------------------------------------------
# DB 隔離骨架
# ---------------------------------------------------------------------------
@pytest.fixture
async def test_engine() -> AsyncIterator[AsyncEngine]:
    """每個 test function 獨立 in-memory SQLite engine。

    StaticPool + check_same_thread=False 是 in-memory + async 必設組合，
    否則不同 connection 看不到同一份 DB。
    PRAGMA foreign_keys=ON 由 create_engine_with_pragma 自動掛上。
    """
    engine = create_engine_with_pragma(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(test_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """每個 test 取一個 AsyncSession。"""
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session


@pytest.fixture
async def client_with_db(
    test_engine: AsyncEngine,
) -> AsyncIterator[AsyncClient]:
    """覆寫 get_db dependency 指向 in-memory engine 的 client。

    同 test 內的 client 與 db_session 看到同一個 engine。
    用法（T2.1+ 的 API 測試）：

        async def test_ponds_create(client_with_db, db_session):
            resp = await client_with_db.post("/api/v1/ponds", json={...})
            ...
    """
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def client_with_demo_user(
    test_engine: AsyncEngine,
) -> AsyncIterator[AsyncClient]:
    """同 client_with_db，但在啟動前先 seed 一個 username='demo' user。

    用途：API 測試需要 get_current_user() 能找到 demo user，否則回 503。
    每個 test function 獨立的 in-memory engine，無污染風險。
    """
    from app.models import User

    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    # 預先建立 demo user
    async with session_factory() as session:
        session.add(User(username="demo"))
        await session.commit()

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
