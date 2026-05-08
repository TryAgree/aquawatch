"""Alert Pydantic schemas。參見 ARCHITECTURE.md §5.2 alerts、§6。"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.alert import AlertCategory, AlertLevel
from app.schemas._common import AwareDatetime, ReadDatetime


class AlertBase(BaseModel):
    """共用欄位（不含 id / 時間戳）。"""

    level: AlertLevel = Field(description="警報嚴重等級；列舉值見 ARCHITECTURE.md §5.2")
    category: AlertCategory = Field(description="警報類別；列舉值見 ARCHITECTURE.md §5.2")
    message: str = Field(description="中文人類可讀說明")
    metric_snapshot: dict[str, Any] = Field(description="觸發當下的水質讀數快照")


class AlertCreate(AlertBase):
    """由警報引擎內部寫入；外部 API 不直接 POST alerts。"""

    pond_id: int
    triggered_at: AwareDatetime


class AlertRead(AlertBase):
    """讀取回應。"""

    id: int
    pond_id: int
    triggered_at: ReadDatetime
    resolved_at: ReadDatetime | None

    model_config = ConfigDict(from_attributes=True)
