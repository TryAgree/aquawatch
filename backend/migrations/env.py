"""Alembic env（async 版）。

參考 SQLAlchemy / Alembic 官方文件「Asynchronous I/O」章節。
本專案後端 engine 為 async（aiosqlite / asyncpg），故以 AsyncEngine
驅動 migration；offline 模式仍用同步 URL（offline 不連 DB）。
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# 從 app 端 import settings 與 Base，並觸發 model 註冊
from app.config import settings
from app.database import Base
from app.models import *  # noqa: F401, F403  確保 Base.metadata 收集所有 model

# Alembic Config 物件。
config = context.config

# 從 settings 注入連線字串（避免重複設定 + .env 不暴露）。
config.set_main_option("sqlalchemy.url", settings.database_url)

# 讀取 alembic.ini 的 logging 設定。
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# autogenerate 偵測 target metadata。
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """offline 模式：不連 DB，只輸出 SQL 腳本。"""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """online 模式（async）：建 AsyncEngine → run_sync 回 sync migration。"""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        future=True,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
