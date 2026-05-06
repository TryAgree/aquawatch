"""pytest fixtures（共用測試基礎設施）。

T1.2 範圍內僅暴露最基本的 async http client fixture，足以測 /health。
DB 隔離（in-memory SQLite / 每測試一個獨立 session）骨架已預留，
完整實作由 T2.5 補完。
"""

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """In-process async HTTP client，直接對 ASGI app 發 request，不啟動真實 server。"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ---------------------------------------------------------------------------
# TODO(T2.5): 完整測試 DB 隔離骨架
#
# 預計補完以下 fixtures（暫不實作，僅占位以鎖定介面）：
#
#   @pytest.fixture
#   async def test_engine() -> AsyncIterator[AsyncEngine]:
#       """每個 test session 一個 in-memory SQLite engine。"""
#       ...
#
#   @pytest.fixture
#   async def db_session(test_engine) -> AsyncIterator[AsyncSession]:
#       """每個 test function 一個乾淨 session（建表 → 跑測試 → drop）。"""
#       ...
#
#   @pytest.fixture
#   def client_with_db(db_session) -> AsyncIterator[AsyncClient]:
#       """覆寫 get_db dependency 指向 in-memory session 的 client。"""
#       ...
#
# 補完時機：T2.5 後端單元測試覆蓋 ponds/readings/alerts API 時。
# ---------------------------------------------------------------------------
