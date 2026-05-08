"""Reading Pydantic schemas。參見 ARCHITECTURE.md §5.2 readings、§6。

datetime 處理見 app.schemas._common（T2.6.1 升級為跨 schema 共用）。
本檔 re-export AwareDatetime / ReadDatetime 維持既有 import 路徑可用。
"""

from pydantic import BaseModel, ConfigDict, Field

from app.models.reading import ReadingSource
from app.schemas._common import AwareDatetime, ReadDatetime

# T2.6.1 升級：validator 集中於 _common.py。
# 此處 re-export 保持既有 `from app.schemas.reading import ReadDatetime`
# 等 import 不破。新代碼建議直接 `from app.schemas._common import ...`。
__all__ = [
    "AwareDatetime",
    "ReadDatetime",
    "ReadingBase",
    "ReadingBatchCreate",
    "ReadingCreate",
    "ReadingRead",
]


class ReadingBase(BaseModel):
    """共用欄位（不含 measured_at；input/output 對 datetime 處理不同）。"""

    do_mg_l: float = Field(description="溶氧（mg/L）")
    ph: float = Field(description="酸鹼值")
    temp_c: float = Field(description="水溫（°C）")
    salinity_ppt: float | None = Field(default=None, description="鹽度（ppt），淡水池為 null")
    source: ReadingSource = Field(description="讀數來源；列舉值見 ARCHITECTURE.md §5.2")


class ReadingCreate(ReadingBase):
    """POST /ponds/{id}/readings 用。

    刻意不包含 pond_id —— 由 URL 路徑參數注入，避免 client 偽造跨池寫入。
    extra='forbid' 確保 client 傳此欄位會立刻 422。
    measured_at 嚴格拒絕 naive datetime。
    """

    model_config = ConfigDict(extra="forbid")
    measured_at: AwareDatetime = Field(description="量測時間（UTC, ISO 8601 含時區）")


class ReadingBatchCreate(BaseModel):
    """POST /ponds/{id}/readings/batch 用。

    wrapper 結構（非純 array）：保留未來加 batch metadata 的彈性
    （source_override、atomic_flag、idempotency_key 等），不必破壞性變更。
    """

    model_config = ConfigDict(extra="forbid")

    readings: list[ReadingCreate] = Field(
        ..., min_length=1, max_length=1000, description="批次寫入的讀數陣列"
    )


class ReadingRead(ReadingBase):
    """讀取回應。measured_at 從 DB 取出時若 naive 自動補 UTC。"""

    id: int
    pond_id: int
    measured_at: ReadDatetime = Field(description="量測時間（UTC, ISO 8601）")

    model_config = ConfigDict(from_attributes=True)
