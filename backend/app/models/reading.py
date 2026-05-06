"""Reading ORM 模型 + 列舉。參見 ARCHITECTURE.md §5.2 readings。"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Index
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.pond import Pond


class ReadingSource(enum.StrEnum):
    """讀數來源列舉（架構書 §5.2 鎖定）。

    sensor=真實感測器，simulator=模擬器產生，manual=人工輸入。
    """

    SENSOR = "sensor"
    SIMULATOR = "simulator"
    MANUAL = "manual"


class Reading(Base):
    """感測器讀數，時序資料。

    每筆紀錄一個時間點的水質快照（DO / pH / 溫度 / 鹽度）。
    高寫入量表，需依 (pond_id, measured_at) 索引加速時間區間查詢。
    """

    __tablename__ = "readings"

    id: Mapped[int] = mapped_column(primary_key=True)
    pond_id: Mapped[int] = mapped_column(ForeignKey("ponds.id", ondelete="CASCADE"))
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    do_mg_l: Mapped[float] = mapped_column(Float)
    ph: Mapped[float] = mapped_column(Float)
    temp_c: Mapped[float] = mapped_column(Float)
    salinity_ppt: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[ReadingSource] = mapped_column(
        SAEnum(ReadingSource, native_enum=False, length=20)
    )

    pond: Mapped[Pond] = relationship(
        back_populates="readings",
        lazy="raise_on_sql",
    )

    # 架構書 §5.2 必建索引：依 pond + 時間查詢時序資料的主要路徑。
    # DESC 由 query 端 ORDER BY 控制；複合索引在 SQLite/PG 對方向不敏感。
    __table_args__ = (Index("ix_readings_pond_measured", "pond_id", "measured_at"),)
