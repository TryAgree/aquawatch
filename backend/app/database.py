"""SQLAlchemy 2.0 async 資料庫連線。參見 ARCHITECTURE.md §3.1、§5。

本模組僅負責 engine / session / dependency 三件事；
ORM 模型（Pond / Reading / Alert / User）於 T1.3 在 app/models/ 內實作後，
再於 app/models/__init__.py 集中匯出，供 alembic 與 metadata.create_all 使用。
"""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# 全域 async engine。echo=False 避免日誌噪音，需要時改 settings 控制。
engine = create_async_engine(settings.database_url, echo=False)

# Session factory。expire_on_commit=False 避免 commit 後存取屬性觸發隱式 IO。
SessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """所有 ORM 模型的 declarative base。實際模型在 T1.3 加入。"""


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI 依賴：每個 request 取得一個 AsyncSession，結束時自動關閉。"""
    async with SessionLocal() as session:
        yield session
