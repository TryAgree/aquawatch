"""池子衍生狀態 endpoint（T2.3 起）。

# 命名說明
本檔處理「池子的衍生資訊」：latest（T2.3）、risk（T4.3）、health（未列）。
與 model 端 `PondStatus` enum 不衝突（enum 是 pond.status 欄位的列舉值，
此 router 是計算出的狀態快照）。

# Endpoints
- GET /ponds/{id}/latest  最新讀數 + 預測 + 趨勢 + 狀態等級

# eager load
LatestResponse 不含 ORM 關聯欄位 → 不 eager load。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api._helpers import get_user_pond_or_404
from app.api.deps import get_current_user
from app.database import get_db
from app.models import Reading, User
from app.schemas import LatestMetrics, LatestResponse, LatestStatusBlock
from app.services import compute_do_trend, compute_status_level, predict_do_30min

router = APIRouter(prefix="/ponds")

# 撈最近 N 筆給 predictor。N=200 在 simulator 10s/筆下 ≈ 33 分鐘，
# 足夠涵蓋 30min trend 計算 + 邊界。未來改變 sensor 頻率時調整此常數。
# 200 筆撈出 < 5ms（命中 ix_readings_pond_measured 索引）。
# 不用「now() - 30min」動態 cutoff：避免 sensor / server 時鐘漂移造成的
# silent bug；改在 predictor 內部用「最後一筆 measured_at - 30min」當錨點。
_LATEST_LOOKBACK_LIMIT = 200


@router.get("/{pond_id}/latest", response_model=LatestResponse)
async def get_pond_latest(
    pond_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LatestResponse:
    """最新讀數 + DO 預測 + 趨勢 + 狀態等級。

    無讀數時回 200 + 全 null（資源存在但無數據，與 404 語意明確區分）。
    """
    await get_user_pond_or_404(pond_id, current_user, db)

    # 取最近 N 筆（DESC）；命中 ix_readings_pond_measured 索引
    result = await db.execute(
        select(Reading)
        .where(Reading.pond_id == pond_id)
        .order_by(Reading.measured_at.desc())
        .limit(_LATEST_LOOKBACK_LIMIT)
    )
    readings_desc = list(result.scalars().all())

    if not readings_desc:
        # 池子存在但無讀數
        return LatestResponse(
            pond_id=pond_id,
            measured_at=None,
            metrics=LatestMetrics(do_mg_l=None, ph=None, temp_c=None),
            status=LatestStatusBlock(
                level=None,
                do_trend=None,
                predicted_do_30min=None,
                warnings=[],
            ),
        )

    # predictor 需升序（時間從小到大）
    readings_asc = list(reversed(readings_desc))
    latest = readings_asc[-1]

    # 抽純資料給 service 層（不傳 ORM 物件）
    points = [(r.measured_at, r.do_mg_l) for r in readings_asc]

    return LatestResponse(
        pond_id=pond_id,
        measured_at=latest.measured_at,
        metrics=LatestMetrics(
            do_mg_l=latest.do_mg_l,
            ph=latest.ph,
            temp_c=latest.temp_c,
        ),
        status=LatestStatusBlock(
            level=compute_status_level(latest.do_mg_l),
            do_trend=compute_do_trend(points),
            predicted_do_30min=predict_do_30min(points),
            warnings=[],  # TODO(T2.4): 警報引擎接通後填活躍警報 keys
        ),
    )
