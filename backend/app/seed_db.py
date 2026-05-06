"""Seed demo 資料：1 user + 3 ponds + 7 天 readings（C 池 5 天）。

用法：

    cd backend
    uv run python -m app.seed_db

產生內容：
- demo user（username="demo"）
- A 池：白蝦，60 天前放苗，含 7 天 readings（每 10 分鐘一筆）
- B 池：吳郭魚，30 天前放苗，含 7 天 readings
- C 池：金目鱸，5 天前放苗，含 5 天 readings（放苗前無讀數）

不 seed alerts、daily_reports —— 警報引擎啟動後自然產生才真實。

冪等性：偵測到 demo user 已存在會 raise，請改用 reset_db.py。
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from simulator import generate_normal_readings
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import SessionLocal
from app.models import Pond, PondStatus, Reading, ReadingSource, Species, User

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _PondSpec:
    """seed 用的池子模板。"""

    name: str
    species: Species
    species_code: str  # simulator 用的純 str 代碼
    volume_m3: float
    stocking_density: float
    salinity_baseline: float | None
    days_since_stocking: int
    readings_days: int  # readings 涵蓋天數


# 三個 demo 池子的模板。
_PONDS: list[_PondSpec] = [
    _PondSpec(
        name="A 池",
        species=Species.WHITE_SHRIMP,
        species_code="white_shrimp",
        volume_m3=200.0,
        stocking_density=80.0,  # 高密度蝦塭
        salinity_baseline=18.0,  # 半鹹水
        days_since_stocking=60,
        readings_days=7,
    ),
    _PondSpec(
        name="B 池",
        species=Species.TILAPIA,
        species_code="tilapia",
        volume_m3=150.0,
        stocking_density=30.0,
        salinity_baseline=None,  # 淡水
        days_since_stocking=30,
        readings_days=7,
    ),
    _PondSpec(
        name="C 池",
        species=Species.SEA_BASS,
        species_code="sea_bass",
        volume_m3=100.0,
        stocking_density=50.0,
        salinity_baseline=25.0,  # 海水
        days_since_stocking=5,
        readings_days=5,  # 放苗才 5 天，readings 也只有 5 天
    ),
]


@dataclass(frozen=True)
class SeedResult:
    """seed 完成後回傳，未來 T2+ 整合測試會用。"""

    user_id: int
    pond_ids: list[int]
    readings_count: int


__all__ = ["SeedResult", "seed"]


def _floor_to_minutes(t: datetime, minutes: int) -> datetime:
    """向下對齊到 N 分鐘整點，方便看圖。"""
    discard = timedelta(
        minutes=t.minute % minutes,
        seconds=t.second,
        microseconds=t.microsecond,
    )
    return t - discard


async def seed(session: AsyncSession) -> SeedResult:
    """寫入 demo 資料。重複呼叫會 raise（請用 reset_db）。"""
    existing = (
        await session.execute(select(User).where(User.username == "demo"))
    ).scalar_one_or_none()
    if existing is not None:
        raise RuntimeError("Demo 資料已存在（username='demo'）；請改用 reset_db.py 清空後重灌。")

    user = User(username="demo")
    session.add(user)
    await session.flush()
    logger.info("建立 demo user (id=%s)", user.id)

    now = _floor_to_minutes(datetime.now(UTC), 10)
    pond_ids: list[int] = []
    total_readings = 0

    for spec in _PONDS:
        pond = Pond(
            user_id=user.id,
            name=spec.name,
            species=spec.species,
            volume_m3=spec.volume_m3,
            stocked_at=date.today() - timedelta(days=spec.days_since_stocking),
            stocking_density=spec.stocking_density,
            status=PondStatus.ACTIVE,
        )
        session.add(pond)
        await session.flush()
        pond_ids.append(pond.id)

        readings_start = now - timedelta(days=spec.readings_days)
        points = list(
            generate_normal_readings(
                start=readings_start,
                end=now,
                interval_minutes=10,
                species=spec.species_code,
                salinity_baseline=spec.salinity_baseline,
            )
        )
        readings = [
            Reading(
                pond_id=pond.id,
                measured_at=p.measured_at,
                do_mg_l=p.do_mg_l,
                ph=p.ph,
                temp_c=p.temp_c,
                salinity_ppt=p.salinity_ppt,
                source=ReadingSource.SIMULATOR,
            )
            for p in points
        ]
        session.add_all(readings)
        total_readings += len(readings)
        logger.info(
            "%s (id=%s, species=%s)：%d 筆 readings",
            spec.name,
            pond.id,
            spec.species_code,
            len(readings),
        )

    await session.commit()
    logger.info("Seed 完成：user=%s, ponds=%s, readings=%d", user.id, pond_ids, total_readings)
    return SeedResult(user_id=user.id, pond_ids=pond_ids, readings_count=total_readings)


async def _main() -> None:
    """CLI 入口。"""
    async with SessionLocal() as session:
        result = await seed(session)
        print(  # noqa: T201  CLI 直接輸出
            f"[OK] Seed done: user_id={result.user_id}, "
            f"pond_ids={result.pond_ids}, readings={result.readings_count}"
        )


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    asyncio.run(_main())


if __name__ == "__main__":
    main()
