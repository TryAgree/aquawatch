"""Pond Pydantic schemas。參見 ARCHITECTURE.md §5.2 ponds、§6。"""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.pond import PondStatus, Species


class PondBase(BaseModel):
    """共用欄位（不含 id / user_id / 時間戳）。"""

    name: str = Field(description="池子名稱，例如『A 池』")
    species: Species = Field(description="養殖物種；列舉值見 ARCHITECTURE.md §5.2")
    volume_m3: float = Field(description="池水量（立方公尺）")
    stocked_at: date = Field(description="放苗日期")
    stocking_density: float = Field(description="放養密度（尾/m³）")
    status: PondStatus = Field(default=PondStatus.ACTIVE, description="營運狀態")


class PondCreate(PondBase):
    """POST /ponds 用。"""

    user_id: int = Field(description="所屬使用者 id")


class PondRead(PondBase):
    """讀取回應。"""

    id: int
    user_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
