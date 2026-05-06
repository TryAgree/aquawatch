"""Reading Pydantic schemas。參見 ARCHITECTURE.md §5.2 readings、§6。

# datetime 處理（input vs output 不對稱）
input（POST body）：嚴格拒絕 naive datetime（時序資料隱形殺手防線）
output（GET response）：DB 回 naive datetime 時補 UTC tzinfo，因為我們的
所有寫入路徑都已驗 tz-aware（input validator + simulator/profiles），
DB 內 100% 是 UTC，只是 SQLite 的 DateTime(timezone=True) 在 SELECT
時不附 tzinfo（PostgreSQL 會附）。讀回來補上不破壞語意。
"""

from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field

from app.models.reading import ReadingSource


def _must_be_aware(v: datetime) -> datetime:
    """守備 tz-aware：時序資料系統的隱形殺手防線。

    naive datetime（無 tzinfo）寫進 DateTime(timezone=True) 欄位時，
    SQLite 寬鬆但 PostgreSQL 嚴格；本地時區會被當作 UTC 解讀，導致
    跨時區部署後資料時間錯位。在 schema 層強制拒絕。
    """
    if v.tzinfo is None:
        raise ValueError("measured_at must be timezone-aware (e.g. include +00:00 or Z)")
    return v


def _assume_utc_if_naive(v: datetime) -> datetime:
    """DB 回讀時若無 tzinfo，補 UTC（SQLite 行為相容）。

    我們的所有寫入路徑都已驗 tz-aware（input validator + simulator），
    DB 內 100% 是 UTC，只是 SQLite SELECT 時不附 tzinfo。補上不破壞語意。
    """
    if v.tzinfo is None:
        return v.replace(tzinfo=UTC)
    return v


# Input：嚴格拒絕 naive
AwareDatetime = Annotated[datetime, AfterValidator(_must_be_aware)]
# Output：寬鬆，補 UTC
ReadDatetime = Annotated[datetime, BeforeValidator(_assume_utc_if_naive)]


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
