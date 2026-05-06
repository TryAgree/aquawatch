"""Reading Pydantic schemas。參見 ARCHITECTURE.md §5.2 readings、§6。"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.reading import ReadingSource


class ReadingBase(BaseModel):
    """共用欄位（不含 id）。"""

    measured_at: datetime = Field(description="量測時間（UTC, ISO 8601）")
    do_mg_l: float = Field(description="溶氧（mg/L）")
    ph: float = Field(description="酸鹼值")
    temp_c: float = Field(description="水溫（°C）")
    salinity_ppt: float | None = Field(default=None, description="鹽度（ppt），淡水池為 null")
    source: ReadingSource = Field(description="讀數來源；列舉值見 ARCHITECTURE.md §5.2")


class ReadingCreate(ReadingBase):
    """POST /ponds/{id}/readings 用（pond_id 由路徑參數帶入，不在 body）。"""


class ReadingRead(ReadingBase):
    """讀取回應。"""

    id: int
    pond_id: int

    model_config = ConfigDict(from_attributes=True)
