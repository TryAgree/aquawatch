"""資料庫初始化腳本：建立所有表。

用法：

    cd backend
    uv run python -m app.init_db

冪等：create_all 內部使用 CREATE TABLE IF NOT EXISTS，重複跑無副作用。
**不做 seed data**（seed 屬於 T1.4）。

⚠️ 與 alembic 並存：
- 本腳本適合 dev / 一鍵起步。
- T1.4 之後 schema 變動請改用 `alembic upgrade head`，以保留版本歷史。
"""

import asyncio
import logging

from app.database import Base, engine
from app.models import *  # noqa: F401, F403  確保所有 model 註冊到 Base.metadata

logger = logging.getLogger(__name__)


async def init_db() -> None:
    """async 建表。"""
    logger.info("建立所有表 (tables=%s)", sorted(Base.metadata.tables.keys()))
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("完成")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    asyncio.run(init_db())


if __name__ == "__main__":
    main()
