"""Alert ORM 模型 + 列舉。參見 ARCHITECTURE.md §5.2 alerts。"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, Text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.pond import Pond


class AlertLevel(enum.StrEnum):
    """警報嚴重等級（架構書 §5.2 鎖定）。"""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertCategory(enum.StrEnum):
    """警報類別（架構書 §5.2 鎖定）。

    ⚠️ §7.1 規則含 temp_low，但本列舉沒有對應值。
    T2.4 警報引擎實作時需走 [ARCH] 修訂決定加 temp_low 或併入其他 category。
    """

    DO_LOW = "do_low"
    PH_ABNORMAL = "ph_abnormal"
    TEMP_HIGH = "temp_high"
    DISEASE_RISK = "disease_risk"
    ANOMALY = "anomaly"


class Alert(Base):
    """警報事件。"""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    pond_id: Mapped[int] = mapped_column(ForeignKey("ponds.id", ondelete="CASCADE"))
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    level: Mapped[AlertLevel] = mapped_column(SAEnum(AlertLevel, native_enum=False, length=20))
    category: Mapped[AlertCategory] = mapped_column(
        SAEnum(AlertCategory, native_enum=False, length=30)
    )
    message: Mapped[str] = mapped_column(Text)
    # 觸發當下的水質快照（do_mg_l / ph / temp_c 等）。跨 DB 用 generic JSON。
    metric_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    pond: Mapped[Pond] = relationship(
        back_populates="alerts",
        lazy="raise_on_sql",
    )
