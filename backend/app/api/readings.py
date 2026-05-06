"""/readings 路由（T2.2）。參見 ARCHITECTURE.md §6.2。

# Endpoints
- GET  /ponds/{id}/readings?range=1h|24h|7d&limit=N  時序查詢
- POST /ponds/{id}/readings                          單筆寫入（不觸警報）
- POST /ponds/{id}/readings/batch                    批次寫入（atomic，最多 1000）

# eager load 策略
ReadingRead 不含關聯欄位 → 全部 endpoint 不 eager load。

# 索引使用
GET 查詢 `WHERE pond_id=X AND measured_at >= cutoff ORDER BY measured_at`
會自動命中複合索引 `ix_readings_pond_measured`。
測試 `test_list_readings_uses_index` 用 EXPLAIN QUERY PLAN 守護。

# user 隔離（IDOR）
所有 endpoint 先用 `get_user_pond_or_404` 守備，他人池一律 404。
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api._helpers import get_user_pond_or_404
from app.api.deps import get_current_user
from app.database import get_db
from app.models import Reading, User
from app.schemas import ReadingBatchCreate, ReadingCreate, ReadingRead

router = APIRouter(prefix="/ponds")

# range enum → timedelta 對照（module-level，避免每次 request 重建）
_RANGE_DELTAS: dict[str, timedelta] = {
    "1h": timedelta(hours=1),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
}

# limit hard cap（架構書 §5.2 readings 是高量級表）
_LIMIT_HARD_CAP = 10000


@router.get("/{pond_id}/readings", response_model=list[ReadingRead])
async def list_readings(
    pond_id: int,
    range: Literal["1h", "24h", "7d"] = Query(  # noqa: A002  shadow stdlib `range` 是 FastAPI 慣用
        default="24h", description="時間範圍快捷選項"
    ),
    limit: int | None = Query(
        default=None,
        ge=1,
        le=_LIMIT_HARD_CAP,
        description=f"最多回傳筆數；省略 = 無限制；hard cap {_LIMIT_HARD_CAP}",
    ),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Reading]:
    """列出指定 pond 在 range 內的 readings，依 measured_at 升序。

    若指定 limit：取「最近 N 筆」（DB 端先降序 limit，再升序回傳，
    避免 Python 端 reversed 吃 memory）。
    """
    # IDOR 守門
    await get_user_pond_or_404(pond_id, current_user, db)

    cutoff = datetime.now(UTC) - _RANGE_DELTAS[range]

    # TODO(T4.1+): 若需自訂時間範圍（圖表縮放），新增 ?start=&end= 參數，
    # 維持 ?range=enum 為「預設快捷」、?start=&end= 為「精確範圍」。

    if limit is None:
        # 沒 limit：直接升序拉，hard cap 由 Pydantic Query le 守備（這條路不走）
        stmt = (
            select(Reading)
            .where(Reading.pond_id == pond_id, Reading.measured_at >= cutoff)
            .order_by(Reading.measured_at.asc())
        )
    else:
        # 有 limit：兩階段
        # 階段 1：DB 端降序取最近 N 個 id（命中複合索引）
        recent_ids_subq = (
            select(Reading.id)
            .where(Reading.pond_id == pond_id, Reading.measured_at >= cutoff)
            .order_by(Reading.measured_at.desc())
            .limit(limit)
        ).subquery()
        # 階段 2：用 ids 升序撈完整資料
        stmt = (
            select(Reading)
            .where(Reading.id.in_(select(recent_ids_subq)))
            .order_by(Reading.measured_at.asc())
        )

    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.post(
    "/{pond_id}/readings",
    response_model=ReadingRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_reading(
    pond_id: int,
    payload: ReadingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Reading:
    """單筆寫入。不觸發警報（警報引擎 T2.4 才接）。"""
    await get_user_pond_or_404(pond_id, current_user, db)
    reading = Reading(**payload.model_dump(), pond_id=pond_id)
    db.add(reading)
    await db.commit()
    await db.refresh(reading)
    return reading


@router.post(
    "/{pond_id}/readings/batch",
    response_model=list[ReadingRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_readings_batch(
    pond_id: int,
    payload: ReadingBatchCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Reading]:
    """批次寫入（atomic）：一筆失敗整批 rollback。最多 1000 筆/次。"""
    await get_user_pond_or_404(pond_id, current_user, db)

    readings = [Reading(**r.model_dump(), pond_id=pond_id) for r in payload.readings]
    db.add_all(readings)

    # 顯式 flush 觸發 DB 端 constraint check（FK / NOT NULL / UNIQUE 等）
    try:
        await db.flush()
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "BATCH_INTEGRITY_ERROR",
                "message": f"Batch insert failed: {e.orig}",
            },
        ) from e

    # 用 SELECT IN 一次撈完整資料（D7=B），比 1000 次 refresh 快 50 倍
    ids = [r.id for r in readings]
    result = await db.execute(select(Reading).where(Reading.id.in_(ids)).order_by(Reading.id))
    fresh_readings = list(result.scalars().all())

    await db.commit()
    return fresh_readings
