"""DB 重置：drop all → init → seed 一條龍（dev 用）。

用法：

    cd backend
    uv run python -m app.reset_db              # 預設含 seed
    uv run python -m app.reset_db --no-seed    # 只重建表，不灌資料

prod 防呆：當 settings.app_env == "prod" 時直接 raise，不執行任何破壞性操作。
"""

from __future__ import annotations

import argparse
import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import *  # noqa: F401, F403  確保 metadata 收集
from app.seed_db import SeedResult, seed

logger = logging.getLogger(__name__)


class ProdResetForbiddenError(RuntimeError):
    """嘗試在 prod 環境跑 reset 時拋出。"""


async def reset(target_engine: AsyncEngine, with_seed: bool = True) -> SeedResult | None:
    """執行 drop_all → create_all → (可選) seed。

    Args:
        target_engine: 要操作的 engine（測試時可注入 in-memory engine）
        with_seed: True 則 reset 後自動灌 demo 資料

    Returns:
        SeedResult（with_seed=True 時）或 None

    Raises:
        ProdResetForbiddenError: 當 settings.app_env == "prod"
    """
    if settings.app_env == "prod":
        raise ProdResetForbiddenError("reset_db 嚴禁在 prod 環境執行（APP_ENV=prod）")

    logger.warning("Reset DB (env=%s, with_seed=%s)", settings.app_env, with_seed)

    async with target_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    logger.info("drop_all + create_all 完成")

    if not with_seed:
        return None

    # 用 target_engine 對應的 session（測試時 SessionLocal 不適用，但 CLI 模式 OK）
    # TODO(T2.x): service layer 成形後重構 session 處理（統一 session factory 注入）
    if target_engine is engine:
        session_ctx = SessionLocal()
    else:
        from sqlalchemy.ext.asyncio import async_sessionmaker

        factory = async_sessionmaker(target_engine, expire_on_commit=False)
        session_ctx = factory()
    async with session_ctx as session:
        return await seed(session)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.reset_db",
        description="Drop all tables, recreate, and seed demo data (dev only).",
    )
    parser.add_argument(
        "--no-seed",
        action="store_true",
        help="只 drop+create，不寫入 demo 資料",
    )
    return parser


async def _main() -> None:
    parser = _build_arg_parser()
    args = parser.parse_args()
    result = await reset(engine, with_seed=not args.no_seed)
    if result is not None:
        print(  # noqa: T201
            f"[OK] Reset done: user_id={result.user_id}, "
            f"pond_ids={result.pond_ids}, readings={result.readings_count}"
        )
    else:
        print("[OK] Reset done (--no-seed: no demo data written)")  # noqa: T201


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    asyncio.run(_main())


if __name__ == "__main__":
    main()
