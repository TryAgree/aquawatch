"""ORM 模型測試。

驗證五件事：
1. 每個 model 可建 instance + insert + select 取回
2. 關聯雙向取得（顯式 selectinload，因 lazy="raise_on_sql"）
3. cascade 行為：刪 pond → readings/alerts/daily_reports 跟著消（外鍵+cascade）
4. readings 索引 ix_readings_pond_measured 存在
5. Pydantic Read schema 可從 ORM 物件正確構造
"""

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    Alert,
    AlertCategory,
    AlertLevel,
    DailyReport,
    Pond,
    PondStatus,
    Reading,
    ReadingSource,
    Species,
    User,
)
from app.schemas import PondRead, ReadingRead


# ---------------------------------------------------------------------------
# 測試共用 helper：建出一組 user → pond → reading/alert/daily_report
# ---------------------------------------------------------------------------
async def _seed_full_tree(session: AsyncSession) -> tuple[User, Pond]:
    user = User(username="demo")
    session.add(user)
    await session.flush()

    pond = Pond(
        user_id=user.id,
        name="A 池",
        species=Species.WHITE_SHRIMP,
        volume_m3=120.0,
        stocked_at=date(2026, 4, 1),
        stocking_density=80.0,
        status=PondStatus.ACTIVE,
    )
    session.add(pond)
    await session.flush()

    reading = Reading(
        pond_id=pond.id,
        measured_at=datetime(2026, 5, 6, 0, 0, 0, tzinfo=UTC),
        do_mg_l=5.8,
        ph=7.9,
        temp_c=28.4,
        salinity_ppt=None,
        source=ReadingSource.SIMULATOR,
    )
    alert = Alert(
        pond_id=pond.id,
        triggered_at=datetime(2026, 5, 6, 0, 5, 0, tzinfo=UTC),
        level=AlertLevel.WARNING,
        category=AlertCategory.DO_CRITICAL,
        message="溶氧偏低",
        metric_snapshot={"do_mg_l": 3.8, "ph": 7.9, "temp_c": 28.4},
    )
    daily_report = DailyReport(
        pond_id=pond.id,
        report_date=date(2026, 5, 6),
        summary_json={"do_mean": 5.4, "alerts_count": 1},
        pdf_path=None,
    )
    session.add_all([reading, alert, daily_report])
    await session.commit()
    return user, pond


# ---------------------------------------------------------------------------
# 1. 每個 model 可建 instance + persist + roundtrip
# ---------------------------------------------------------------------------
async def test_create_and_roundtrip_all_models(db_session: AsyncSession) -> None:
    """五個 model 全部可建立 + insert + select 取回，欄位值一致。"""
    user, pond = await _seed_full_tree(db_session)

    fetched_user = (await db_session.execute(select(User).where(User.id == user.id))).scalar_one()
    assert fetched_user.username == "demo"
    assert fetched_user.created_at is not None

    fetched_pond = (await db_session.execute(select(Pond).where(Pond.id == pond.id))).scalar_one()
    assert fetched_pond.species is Species.WHITE_SHRIMP
    assert fetched_pond.status is PondStatus.ACTIVE
    assert fetched_pond.stocked_at == date(2026, 4, 1)

    readings = (await db_session.execute(select(Reading))).scalars().all()
    assert len(readings) == 1
    assert readings[0].source is ReadingSource.SIMULATOR
    assert readings[0].salinity_ppt is None

    alerts = (await db_session.execute(select(Alert))).scalars().all()
    assert len(alerts) == 1
    assert alerts[0].level is AlertLevel.WARNING
    assert alerts[0].metric_snapshot["do_mg_l"] == 3.8

    daily_reports = (await db_session.execute(select(DailyReport))).scalars().all()
    assert len(daily_reports) == 1
    assert daily_reports[0].summary_json["alerts_count"] == 1


# ---------------------------------------------------------------------------
# 2. 關聯雙向取得（必須顯式 selectinload，否則 lazy="raise_on_sql" 會噴）
# ---------------------------------------------------------------------------
async def test_relationships_both_directions(db_session: AsyncSession) -> None:
    """User.ponds、Pond.user/readings/alerts/daily_reports 皆可取得。"""
    user, pond = await _seed_full_tree(db_session)
    db_session.expunge_all()  # 清掉 identity map，強制重新 load

    user_loaded = (
        await db_session.execute(
            select(User).where(User.id == user.id).options(selectinload(User.ponds))
        )
    ).scalar_one()
    assert len(user_loaded.ponds) == 1
    assert user_loaded.ponds[0].name == "A 池"

    pond_loaded = (
        await db_session.execute(
            select(Pond)
            .where(Pond.id == pond.id)
            .options(
                selectinload(Pond.user),
                selectinload(Pond.readings),
                selectinload(Pond.alerts),
                selectinload(Pond.daily_reports),
            )
        )
    ).scalar_one()
    assert pond_loaded.user.username == "demo"
    assert len(pond_loaded.readings) == 1
    assert len(pond_loaded.alerts) == 1
    assert len(pond_loaded.daily_reports) == 1


async def test_lazy_load_raises_without_eager(db_session: AsyncSession) -> None:
    """未顯式 eager load 時，存取關聯應噴 InvalidRequestError（lazy="raise_on_sql" 守門）。

    這個測試保護「Async Query Conventions」不被無聲打破。
    """
    _, pond = await _seed_full_tree(db_session)
    db_session.expunge_all()

    pond_no_eager = (await db_session.execute(select(Pond).where(Pond.id == pond.id))).scalar_one()

    with pytest.raises(InvalidRequestError, match="raise_on_sql"):
        _ = pond_no_eager.readings  # 應噴錯


# ---------------------------------------------------------------------------
# 3. cascade：刪 Pond 時 readings / alerts / daily_reports 必須一起消失
#    這個測試也是 SQLite PRAGMA foreign_keys 是否真開啟的關鍵防線
# ---------------------------------------------------------------------------
async def test_cascade_delete_pond(db_session: AsyncSession) -> None:
    """刪除一個 Pond 後，其下所有子表資料必須清空（驗 cascade + PRAGMA）。"""
    user, pond = await _seed_full_tree(db_session)
    pond_id = pond.id

    # 先確認子表資料的確存在
    assert (await db_session.execute(select(Reading))).scalars().all()
    assert (await db_session.execute(select(Alert))).scalars().all()
    assert (await db_session.execute(select(DailyReport))).scalars().all()

    # 從 ORM 端 cascade 刪除（透過 user.ponds 關聯刪除以走 ORM cascade）
    user_loaded = (
        await db_session.execute(
            select(User).where(User.id == user.id).options(selectinload(User.ponds))
        )
    ).scalar_one()
    user_loaded.ponds.clear()  # 觸發 delete-orphan
    await db_session.commit()

    # Pond 應消失
    assert (
        await db_session.execute(select(Pond).where(Pond.id == pond_id))
    ).scalar_one_or_none() is None

    # 所有子表也應一起消
    assert not (await db_session.execute(select(Reading))).scalars().all()
    assert not (await db_session.execute(select(Alert))).scalars().all()
    assert not (await db_session.execute(select(DailyReport))).scalars().all()


# ---------------------------------------------------------------------------
# 4. readings 索引存在
# ---------------------------------------------------------------------------
async def test_readings_index_exists(test_engine: AsyncEngine) -> None:
    """ix_readings_pond_measured 必須建立。"""

    def _check(conn) -> list[str]:
        insp = inspect(conn)
        return [idx["name"] for idx in insp.get_indexes("readings")]

    async with test_engine.connect() as conn:
        names = await conn.run_sync(_check)

    assert "ix_readings_pond_measured" in names


# ---------------------------------------------------------------------------
# 5. Pydantic Read schema 可從 ORM 物件構造
# ---------------------------------------------------------------------------
async def test_schemas_from_orm_attributes(db_session: AsyncSession) -> None:
    """XxxRead.model_validate(orm_obj) 應正確構造（from_attributes=True）。"""
    user, pond = await _seed_full_tree(db_session)

    pond_orm = (await db_session.execute(select(Pond).where(Pond.id == pond.id))).scalar_one()
    pond_read = PondRead.model_validate(pond_orm)
    assert pond_read.id == pond.id
    assert pond_read.species is Species.WHITE_SHRIMP

    reading_orm = (await db_session.execute(select(Reading))).scalars().first()
    assert reading_orm is not None
    reading_read = ReadingRead.model_validate(reading_orm)
    assert reading_read.do_mg_l == 5.8
    assert reading_read.source is ReadingSource.SIMULATOR
