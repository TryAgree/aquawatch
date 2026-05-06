"""Latest pond status response schema。參見 ARCHITECTURE.md §6.3。"""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.reading import ReadDatetime


class LatestMetrics(BaseModel):
    """metrics 區塊。所有欄位 nullable（無 readings 時全 null）。"""

    do_mg_l: float | None = Field(description="溶氧（mg/L）")
    ph: float | None = Field(description="酸鹼值")
    temp_c: float | None = Field(description="水溫（°C）")


class LatestStatusBlock(BaseModel):
    """status 區塊。

    - level / do_trend / predicted_do_30min 在資料不足時為 null
    - warnings 為 list[str]：T2.3 階段固定為 []
    """

    level: Literal["normal", "warning", "critical"] | None = Field(
        description="當前狀態等級（依 DO 門檻；T2.4 改用 alerts table）"
    )
    do_trend: Literal["rising", "falling", "stable"] | None = Field(
        description="DO 趨勢（最後一筆 vs 過去 30 分鐘平均，閾值 0.3 mg/L）"
    )
    predicted_do_30min: float | None = Field(
        description="線性回歸外推「最後一筆 + 30 分鐘」的 DO 預測值"
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="當前活躍的警報 keys。TODO(T2.4): 警報引擎接通後填實際值",
    )


class LatestResponse(BaseModel):
    """GET /ponds/{id}/latest 回應，嚴守架構書 §6.3 範例結構。"""

    pond_id: int
    measured_at: ReadDatetime | None = Field(description="最後一筆讀數時間；無讀數時為 null")
    metrics: LatestMetrics
    status: LatestStatusBlock
