"""池子衍生狀態 endpoint（T2.3 + T2.4）。

# Endpoints
- GET /ponds/{id}/latest  最新讀數 + 預測 + 趨勢 + 狀態等級 + 活躍警報

# T2.4 整合 alerts table
- status.level: open alerts 的最高等級（critical > warning > info）
  無 open alerts 時 fallback 用 compute_status_level(do_mg_l)（T2.3 邏輯）
- status.warnings: 當前 open alerts 的 category list
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api._helpers import get_user_pond_or_404
from app.api.deps import get_current_user
from app.database import get_db
from app.models import Alert, AlertLevel, Reading, User
from app.schemas import LatestMetrics, LatestResponse, LatestStatusBlock
from app.services import compute_do_trend, compute_status_level, predict_do_30min

router = APIRouter(prefix="/ponds")

# 撈最近 N 筆給 predictor。N=200 在 simulator 10s/筆下 ≈ 33 分鐘，
# 足夠涵蓋 30min trend 計算 + 邊界。200 筆撈出 < 5ms（命中索引）。
# 不用「now() - 30min」動態 cutoff：避免 sensor / server 時鐘漂移造成的
# silent bug；改在 predictor 內部用「最後一筆 measured_at - 30min」當錨點。
_LATEST_LOOKBACK_LIMIT = 200

# AlertLevel 嚴重度排序（critical > warning > info）
_LEVEL_ORDER: dict[AlertLevel, int] = {
    AlertLevel.INFO: 0,
    AlertLevel.WARNING: 1,
    AlertLevel.CRITICAL: 2,
}


@router.get("/{pond_id}/latest", response_model=LatestResponse)
async def get_pond_latest(
    pond_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LatestResponse:
    """最新讀數 + DO 預測 + 趨勢 + 狀態等級 + 活躍警報。"""
    await get_user_pond_or_404(pond_id, current_user, db)

    # 取最近 N 筆 readings
    result = await db.execute(
        select(Reading)
        .where(Reading.pond_id == pond_id)
        .order_by(Reading.measured_at.desc())
        .limit(_LATEST_LOOKBACK_LIMIT)
    )
    readings_desc = list(result.scalars().all())

    # 取當前池的 open alerts（resolved_at IS NULL）
    open_alerts_result = await db.execute(
        select(Alert)
        .where(Alert.pond_id == pond_id, Alert.resolved_at.is_(None))
        .order_by(Alert.triggered_at.desc())
    )
    open_alerts = list(open_alerts_result.scalars().all())
    warnings = [a.category.value for a in open_alerts]

    if not readings_desc:
        # 池子存在但無讀數：仍可能有歷史 alerts
        level = max(open_alerts, key=lambda a: _LEVEL_ORDER[a.level]).level if open_alerts else None
        return LatestResponse(
            pond_id=pond_id,
            measured_at=None,
            metrics=LatestMetrics(do_mg_l=None, ph=None, temp_c=None),
            status=LatestStatusBlock(
                level=level,
                do_trend=None,
                predicted_do_30min=None,
                warnings=warnings,
            ),
        )

    readings_asc = list(reversed(readings_desc))
    latest = readings_asc[-1]
    points = [(r.measured_at, r.do_mg_l) for r in readings_asc]

    # status.level：open alerts 的最高等級；無則 fallback compute_status_level
    if open_alerts:
        level = max(open_alerts, key=lambda a: _LEVEL_ORDER[a.level]).level
    else:
        level = compute_status_level(latest.do_mg_l)

    return LatestResponse(
        pond_id=pond_id,
        measured_at=latest.measured_at,
        metrics=LatestMetrics(
            do_mg_l=latest.do_mg_l,
            ph=latest.ph,
            temp_c=latest.temp_c,
        ),
        status=LatestStatusBlock(
            level=level,
            do_trend=compute_do_trend(points),
            predicted_do_30min=predict_do_30min(points),
            warnings=warnings,
        ),
    )
