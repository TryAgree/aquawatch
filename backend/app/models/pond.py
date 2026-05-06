"""Pond ORM 模型 + 列舉。參見 ARCHITECTURE.md §5.2 ponds。"""

from __future__ import annotations

import enum
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, Float, ForeignKey, String, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.daily_report import DailyReport
    from app.models.reading import Reading
    from app.models.user import User


class Species(enum.StrEnum):
    """養殖物種列舉（架構書 §5.2 鎖定）。"""

    WHITE_SHRIMP = "white_shrimp"  # 白蝦
    TILAPIA = "tilapia"  # 吳郭魚
    GROUPER = "grouper"  # 石斑
    MILKFISH = "milkfish"  # 虱目魚
    SEA_BASS = "sea_bass"  # 金目鱸
    OTHER = "other"  # 逃生口；新增物種需走 [ARCH] 修訂


class PondStatus(enum.StrEnum):
    """池子營運狀態列舉（架構書 §5.2 鎖定）。"""

    ACTIVE = "active"
    PAUSED = "paused"
    HARVESTED = "harvested"


class Pond(Base):
    """養殖池。"""

    __tablename__ = "ponds"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(50))
    species: Mapped[Species] = mapped_column(SAEnum(Species, native_enum=False, length=20))
    volume_m3: Mapped[float] = mapped_column(Float)
    stocked_at: Mapped[date] = mapped_column(Date)
    stocking_density: Mapped[float] = mapped_column(Float)
    status: Mapped[PondStatus] = mapped_column(
        SAEnum(PondStatus, native_enum=False, length=20),
        default=PondStatus.ACTIVE,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    user: Mapped[User] = relationship(
        back_populates="ponds",
        lazy="raise_on_sql",
    )
    readings: Mapped[list[Reading]] = relationship(
        back_populates="pond",
        cascade="all, delete-orphan",
        lazy="raise_on_sql",
    )
    alerts: Mapped[list[Alert]] = relationship(
        back_populates="pond",
        cascade="all, delete-orphan",
        lazy="raise_on_sql",
    )
    daily_reports: Mapped[list[DailyReport]] = relationship(
        back_populates="pond",
        cascade="all, delete-orphan",
        lazy="raise_on_sql",
    )
