"""SQLAlchemy 2.0 async 資料庫連線。參見 ARCHITECTURE.md §3.1、§5。

本模組負責 engine / session / dependency / Base / SQLite PRAGMA hook。
ORM 模型集中於 app/models/，由 app/models/__init__.py re-export。
"""

from collections.abc import AsyncIterator

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


def _enable_sqlite_foreign_keys(engine_: AsyncEngine) -> None:
    """為 SQLite 開啟 PRAGMA foreign_keys=ON。

    SQLite 預設關閉外鍵約束，導致 cascade / ON DELETE 完全失效。
    必須在 engine 的每個 connect 事件掛 listener，才能保證每條連線都開啟。
    生產環境改用 PostgreSQL 後此 hook 為 no-op。
    """
    if not engine_.url.drivername.startswith("sqlite"):
        return  # pragma: no cover  生產 PG 環境不走此路徑；測試環境一律 sqlite

    @event.listens_for(engine_.sync_engine, "connect")
    def _set_pragma(dbapi_conn, _conn_record):  # type: ignore[no-untyped-def]
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_engine_with_pragma(database_url: str, **kwargs) -> AsyncEngine:
    """建立 AsyncEngine 並掛上 SQLite PRAGMA hook。"""
    engine_ = create_async_engine(database_url, **kwargs)
    _enable_sqlite_foreign_keys(engine_)
    return engine_


# 全域 async engine。echo=False 避免日誌噪音，需要時改 settings 控制。
engine: AsyncEngine = create_engine_with_pragma(settings.database_url, echo=False)

# Session factory。expire_on_commit=False 避免 commit 後存取屬性觸發隱式 IO。
SessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """所有 ORM 模型的 declarative base。"""


async def get_db() -> AsyncIterator[AsyncSession]:  # pragma: no cover
    """FastAPI 依賴：每個 request 取得一個 AsyncSession，結束時自動關閉。

    pragma 說明：測試走 dependency_overrides 注入 in-memory engine，
    此函式體本身在測試中不會被呼叫（生產環境才走）。
    """
    async with SessionLocal() as session:
        yield session


# 確保 Engine type 被外部 import 時可見（測試用）
__all__ = [
    "Base",
    "Engine",
    "SessionLocal",
    "create_engine_with_pragma",
    "engine",
    "get_db",
]
