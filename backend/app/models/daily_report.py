"""DailyReport ORM 模型。參見 ARCHITECTURE.md §5.2 daily_reports。"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.pond import Pond


class DailyReport(Base):
    """每日彙整報表。"""

    __tablename__ = "daily_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    pond_id: Mapped[int] = mapped_column(ForeignKey("ponds.id", ondelete="CASCADE"))
    report_date: Mapped[date] = mapped_column(Date)
    # 當日均值、極值、警報統計
    summary_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    pdf_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    pond: Mapped[Pond] = relationship(
        back_populates="daily_reports",
        lazy="raise_on_sql",
    )
