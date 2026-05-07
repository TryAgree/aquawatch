"""/readings 路由（T2.2 + T2.4）。參見 ARCHITECTURE.md §6.2。

# Endpoints
- GET  /ponds/{id}/readings?range=1h|24h|7d&limit=N  時序查詢
- POST /ponds/{id}/readings                          單筆寫入 + 同步觸發警報
- POST /ponds/{id}/readings/batch                    批次寫入（atomic，最多 1000）+ 警報

# eager load 策略
ReadingRead 不含關聯欄位 → 全部 endpoint 不 eager load。

# 警報觸發（T2.4）
寫入後同 transaction 呼叫 alert_engine.evaluate_reading：
- 失敗整批 rollback（含 readings）— D6=A 阿恩明示 atomic 不妥協
- 去抖動 cutoff 以 reading.measured_at 為錨點（不依賴 server now）
- critical 穿透去抖動（架構書 §7.2）
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api._helpers import get_user_pond_or_404
from app.api.deps import get_current_user
from app.database import get_db
from app.models import Alert, AlertCategory, Reading, User
from app.schemas import ReadingBatchCreate, ReadingCreate, ReadingRead
from app.services import AlertCandidate, ReadingSnapshot, evaluate_reading

router = APIRouter(prefix="/ponds")

# range enum → timedelta 對照
_RANGE_DELTAS: dict[str, timedelta] = {
    "1h": timedelta(hours=1),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
}

_LIMIT_HARD_CAP = 10000

# 警報觸發時的歷史視窗（給 do_warning 持續判定 + predict_do_30min 用）
_ALERT_LOOKBACK = timedelta(minutes=30)
# 去抖動視窗（架構書 §7.2）
_SUPPRESSION_WINDOW = timedelta(minutes=30)


# ---------------------------------------------------------------------------
# GET /ponds/{id}/readings
# ---------------------------------------------------------------------------
@router.get("/{pond_id}/readings", response_model=list[ReadingRead])
async def list_readings(
    pond_id: int,
    range: Literal["1h", "24h", "7d"] = Query(  # noqa: A002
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

    若指定 limit：取「最近 N 筆」（DB 端先降序 limit、再升序回傳）。
    """
    await get_user_pond_or_404(pond_id, current_user, db)
    cutoff = datetime.now(UTC) - _RANGE_DELTAS[range]

    # TODO(T4.1+): 若需自訂時間範圍（圖表縮放），新增 ?start=&end= 參數，
    # 維持 ?range=enum 為「預設快捷」、?start=&end= 為「精確範圍」。

    if limit is None:
        stmt = (
            select(Reading)
            .where(Reading.pond_id == pond_id, Reading.measured_at >= cutoff)
            .order_by(Reading.measured_at.asc())
        )
    else:
        recent_ids_subq = (
            select(Reading.id)
            .where(Reading.pond_id == pond_id, Reading.measured_at >= cutoff)
            .order_by(Reading.measured_at.desc())
            .limit(limit)
        ).subquery()
        stmt = (
            select(Reading)
            .where(Reading.id.in_(select(recent_ids_subq)))
            .order_by(Reading.measured_at.asc())
        )

    result = await db.execute(stmt)
    return list(result.scalars().all())


# ---------------------------------------------------------------------------
# Alert 觸發 helpers
# ---------------------------------------------------------------------------
def _to_snapshot(r: Reading) -> ReadingSnapshot:
    """ORM Reading → 純資料 ReadingSnapshot。

    SQLite 從 DateTime(timezone=True) 欄位回讀時不附 tzinfo（PG 會附）。
    我們系統內存的 100% 是 UTC（input validator 守備），補上 tzinfo 不
    破壞語意，且 alert_engine 內部比較才不會踩 naive-vs-aware TypeError。
    """
    measured_at = r.measured_at
    if measured_at.tzinfo is None:
        measured_at = measured_at.replace(tzinfo=UTC)
    return ReadingSnapshot(
        measured_at=measured_at,
        do_mg_l=r.do_mg_l,
        ph=r.ph,
        temp_c=r.temp_c,
        salinity_ppt=r.salinity_ppt,
    )


async def _fetch_alert_context(
    db: AsyncSession, pond_id: int, earliest_measured_at: datetime
) -> tuple[list[ReadingSnapshot], set[AlertCategory]]:
    """一次撈警報引擎需要的歷史 readings + 過去 30 分鐘已觸發 categories。

    一次撈完讓 batch 內每筆 reading 重用，避免 N+1。

    Args:
        earliest_measured_at: batch 中最早 reading 的 measured_at；用此往前
            推 30 分鐘作為查詢起點，涵蓋 do_warning 連續判定所需歷史 + 去抖動
    """
    history_cutoff = earliest_measured_at - _ALERT_LOOKBACK
    suppression_cutoff = earliest_measured_at - _SUPPRESSION_WINDOW

    # 歷史 readings（已存在 DB 的；同 batch 內新加的由呼叫端合併）
    hist_result = await db.execute(
        select(Reading)
        .where(Reading.pond_id == pond_id, Reading.measured_at >= history_cutoff)
        .order_by(Reading.measured_at.asc())
    )
    history = [_to_snapshot(r) for r in hist_result.scalars().all()]

    # 過去 30 分鐘已觸發過的 categories（含 resolved_at 已設的，
    # 避免一 resolve 立刻重複觸發；架構書 §7.2）
    sup_result = await db.execute(
        select(Alert.category).where(
            Alert.pond_id == pond_id,
            Alert.triggered_at >= suppression_cutoff,
        )
    )
    suppressed = set(sup_result.scalars().all())

    return history, suppressed


def _evaluate_batch(
    new_readings: Sequence[Reading],
    history: list[ReadingSnapshot],
    suppressed: set[AlertCategory],
) -> list[AlertCandidate]:
    """對 batch 中每筆 reading 評估警報，逐筆累積 history 與 suppressed。

    同 batch 內某 category 觸發第一次後不再觸發（D5=A）。
    critical 穿透 suppressed（在 evaluate_reading 內處理）— 但同 batch 內
    若已有 critical 則不重複建（這裡 simply 加進 suppressed 並依賴 evaluate
    對其他 rule 跳過、critical 仍會通過）。

    為了讓「同 batch 內 critical 也只建一次」，我們在 critical 觸發後也將
    其加入 suppressed。
    """
    candidates: list[AlertCandidate] = []
    # 不複製 suppressed：同 batch 內逐筆累積；外層 caller 傳入的是過去 30 分鐘 DB
    # 已觸發 categories，加入 batch 內新觸發的也算去抖動範圍
    for r in new_readings:
        snap = _to_snapshot(r)
        new_alerts = evaluate_reading(snap, history, suppressed)
        for a in new_alerts:
            candidates.append(a)
            suppressed.add(a.category)
        history.append(snap)
    return candidates


def _build_alert_orm(c: AlertCandidate, pond_id: int) -> Alert:
    """AlertCandidate（純資料）→ ORM Alert。"""
    return Alert(
        pond_id=pond_id,
        triggered_at=c.triggered_at,
        level=c.level,
        category=c.category,
        message=c.message,
        metric_snapshot=c.metric_snapshot,
    )


# ---------------------------------------------------------------------------
# POST /ponds/{id}/readings  (single)
# ---------------------------------------------------------------------------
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
    """單筆寫入 + 同步觸發警報引擎。"""
    await get_user_pond_or_404(pond_id, current_user, db)

    reading = Reading(**payload.model_dump(), pond_id=pond_id)
    db.add(reading)

    # 警報評估（同 transaction）
    history, suppressed = await _fetch_alert_context(db, pond_id, reading.measured_at)
    candidates = _evaluate_batch([reading], history, suppressed)
    db.add_all(_build_alert_orm(c, pond_id) for c in candidates)

    try:
        await db.flush()
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "READING_INTEGRITY_ERROR", "message": str(e.orig)},
        ) from e

    await db.commit()
    await db.refresh(reading)
    return reading


# ---------------------------------------------------------------------------
# POST /ponds/{id}/readings/batch
# ---------------------------------------------------------------------------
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
    """批次寫入（atomic）+ 同步警報。一筆失敗整批 rollback。最多 1000 筆。"""
    await get_user_pond_or_404(pond_id, current_user, db)

    readings = [Reading(**r.model_dump(), pond_id=pond_id) for r in payload.readings]
    db.add_all(readings)

    # 警報評估：用 batch 中最早 measured_at 推 30 分鐘 history
    earliest = min(r.measured_at for r in readings)
    history, suppressed = await _fetch_alert_context(db, pond_id, earliest)

    # 為了讓 batch 中的 reading 按時序評估，先依 measured_at 排序
    sorted_readings = sorted(readings, key=lambda r: r.measured_at)
    candidates = _evaluate_batch(sorted_readings, history, suppressed)
    db.add_all(_build_alert_orm(c, pond_id) for c in candidates)

    try:
        await db.flush()
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "code": "BATCH_INTEGRITY_ERROR",
                "message": f"Batch insert failed: {e.orig}",
            },
        ) from e

    # 用 SELECT IN 一次撈完整資料
    ids = [r.id for r in readings]
    result = await db.execute(select(Reading).where(Reading.id.in_(ids)).order_by(Reading.id))
    fresh_readings = list(result.scalars().all())

    await db.commit()
    return fresh_readings
