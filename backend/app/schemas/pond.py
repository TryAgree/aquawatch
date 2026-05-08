"""Pond Pydantic schemas。參見 ARCHITECTURE.md §5.2 ponds、§6。"""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.models.pond import PondStatus, Species
from app.schemas._common import ReadDatetime


class PondBase(BaseModel):
    """共用欄位（不含 id / user_id / 時間戳）。"""

    name: str = Field(description="池子名稱，例如『A 池』")
    species: Species = Field(description="養殖物種；列舉值見 ARCHITECTURE.md §5.2")
    volume_m3: float = Field(description="池水量（立方公尺）")
    stocked_at: date = Field(description="放苗日期")
    stocking_density: float = Field(description="放養密度（尾/m³）")
    status: PondStatus = Field(default=PondStatus.ACTIVE, description="營運狀態")


class PondCreate(PondBase):
    """POST /ponds 用。

    刻意不包含 user_id —— 由 get_current_user dependency 注入到 ORM，
    避免 client 偽造他人 user_id 跨用戶建立資源。
    extra='forbid' 確保 client 傳此欄位會立刻 422。
    """

    model_config = ConfigDict(extra="forbid")


class PondUpdate(BaseModel):
    """部分更新池資訊。

    刻意不包含 stocked_at —— 放苗日期是歷史事實，不允許修改（會讓
    後續所有日齡計算錯亂）。extra='forbid' 確保 client 傳此欄位
    會立刻 422，由 schema 即合約守住業務規則，不在 endpoint 內手寫檢查。
    """

    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    species: Species | None = None
    volume_m3: float | None = None
    stocking_density: float | None = None
    status: PondStatus | None = None


class PondRead(PondBase):
    """讀取回應。"""

    id: int
    user_id: int
    created_at: ReadDatetime

    model_config = ConfigDict(from_attributes=True)
