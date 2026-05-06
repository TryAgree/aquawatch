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

    T2.4 修訂：原 do_low 拆為三個更精細的 DO 類別：
    - do_critical：DO < 3.0（瞬時觸發，critical 等級，穿透去抖動）
    - do_warning：DO < 4.0 連續 10 分鐘（持續判定，warning 等級）
    - do_predicted：predict_do_30min < 4.0（預測警示，warning 等級）
    """

    DO_CRITICAL = "do_critical"
    DO_WARNING = "do_warning"
    DO_PREDICTED = "do_predicted"
    PH_ABNORMAL = "ph_abnormal"
    TEMP_HIGH = "temp_high"
    TEMP_LOW = "temp_low"  # 新增（T2.4 [ARCH] 修訂）
    ANOMALY = "anomaly"  # 占位：T4.2 Isolation Forest 才產生
    DISEASE_RISK = "disease_risk"  # 占位：T4.3 規則引擎才產生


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
