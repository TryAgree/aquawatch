"""Cascade delete 整合測試（T2.5）。

# 為什麼需要這個測試
T1.3 model 層測試（test_cascade_delete_pond）已守備過 pond → readings/alerts
的 cascade，但**只測一層 + 沒含 daily_reports**。本測試擴展深度：

1. user → pond → readings/alerts/daily_reports（三層 cascade 完整鏈）
2. 同時驗證 SQLite PRAGMA foreign_keys=ON 在實際使用情境下生效

# 為什麼不走 API
架構書 §6.2 沒有 DELETE /ponds endpoint（業務語意：軟刪走 status='harvested'）。
本測試走 ORM 直接刪除，模擬未來可能新增的 admin 工具或 cleanup script。

# 守備未來
若有人將來加 admin DELETE 功能或 schema 變動造成 cascade 失效，這個測試
會立刻紅燈。
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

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


async def _seed_full_tree(test_engine: AsyncEngine, username: str = "alice") -> dict[str, int]:
    """建一個完整的 user → pond → readings/alerts/daily_reports 樹。

    回傳各層的 id 字典，方便測試斷言。
    """
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    now = datetime.now(UTC)
    async with factory() as session:
        user = User(username=username)
        session.add(user)
        await session.flush()

        pond = Pond(
            user_id=user.id,
            name=f"{username} 池",
            species=Species.WHITE_SHRIMP,
            volume_m3=100.0,
            stocked_at=date(2026, 4, 1),
            stocking_density=50.0,
            status=PondStatus.ACTIVE,
        )
        session.add(pond)
        await session.flush()

        readings = [
            Reading(
                pond_id=pond.id,
                measured_at=now - timedelta(minutes=i),
                do_mg_l=5.0,
                ph=7.9,
                temp_c=28.0,
                salinity_ppt=18.0,
                source=ReadingSource.SIMULATOR,
            )
            for i in (1, 2, 3)
        ]
        alert = Alert(
            pond_id=pond.id,
            triggered_at=now - timedelta(minutes=5),
            level=AlertLevel.CRITICAL,
            category=AlertCategory.DO_CRITICAL,
            message="cascade test alert",
            metric_snapshot={"do_mg_l": 2.5},
        )
        report = DailyReport(
            pond_id=pond.id,
            report_date=date(2026, 5, 6),
            summary_json={"alerts_count": 1},
        )
        session.add_all([*readings, alert, report])
        await session.commit()

        return {
            "user_id": user.id,
            "pond_id": pond.id,
            "reading_ids": [r.id for r in readings],
            "alert_id": alert.id,
            "report_id": report.id,
        }


# ---------------------------------------------------------------------------
async def test_delete_pond_cascades_readings_alerts_daily_reports(
    test_engine: AsyncEngine,
) -> None:
    """刪除 pond → readings + alerts + daily_reports 全部 cascade 清空。

    擴展自 T1.3 test_cascade_delete_pond，本案多覆蓋 daily_reports
    （T1.3 該案 alert/daily_report seed 但只斷言 readings）。
    """
    ids = await _seed_full_tree(test_engine)
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    # 確認子表資料存在
    async with factory() as session:
        assert (await session.execute(select(Reading))).scalars().all()
        assert (await session.execute(select(Alert))).scalars().all()
        assert (await session.execute(select(DailyReport))).scalars().all()

    # 刪 pond（DB-level CASCADE + ORM cascade='all, delete-orphan'）
    async with factory() as session:
        pond = (await session.execute(select(Pond).where(Pond.id == ids["pond_id"]))).scalar_one()
        await session.delete(pond)
        await session.commit()

    # 三個子表都該空
    async with factory() as session:
        assert (await session.execute(select(Pond))).scalars().all() == []
        assert (await session.execute(select(Reading))).scalars().all() == []
        assert (await session.execute(select(Alert))).scalars().all() == []
        assert (await session.execute(select(DailyReport))).scalars().all() == []
        # User 仍在（未刪）
        assert (await session.execute(select(User))).scalars().all()


async def test_delete_user_cascades_pond_and_grandchildren(
    test_engine: AsyncEngine,
) -> None:
    """刪 user → ponds + 所有 grandchildren（readings/alerts/daily_reports）全消。

    深層 cascade 測試。守備 SQLite PRAGMA foreign_keys=ON 跨多層生效。
    """
    ids = await _seed_full_tree(test_engine, username="alice")
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    # 刪 user
    async with factory() as session:
        user = (await session.execute(select(User).where(User.id == ids["user_id"]))).scalar_one()
        await session.delete(user)
        await session.commit()

    # 全部 4 層皆空
    async with factory() as session:
        assert (await session.execute(select(User))).scalars().all() == []
        assert (await session.execute(select(Pond))).scalars().all() == []
        assert (await session.execute(select(Reading))).scalars().all() == []
        assert (await session.execute(select(Alert))).scalars().all() == []
        assert (await session.execute(select(DailyReport))).scalars().all() == []


async def test_delete_user_isolates_to_only_that_user(
    test_engine: AsyncEngine,
) -> None:
    """刪 alice 不應影響 bob 的池與其子資料（user 隔離守備）。"""
    alice_ids = await _seed_full_tree(test_engine, username="alice")
    bob_ids = await _seed_full_tree(test_engine, username="bob")
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    # 刪 alice
    async with factory() as session:
        alice = (
            await session.execute(select(User).where(User.id == alice_ids["user_id"]))
        ).scalar_one()
        await session.delete(alice)
        await session.commit()

    # bob 的全部資料應仍在
    async with factory() as session:
        users = (await session.execute(select(User))).scalars().all()
        assert len(users) == 1
        assert users[0].username == "bob"

        ponds = (await session.execute(select(Pond))).scalars().all()
        assert len(ponds) == 1
        assert ponds[0].id == bob_ids["pond_id"]

        readings = (await session.execute(select(Reading))).scalars().all()
        assert len(readings) == 3
        assert all(r.pond_id == bob_ids["pond_id"] for r in readings)

        # alice 的 alert/report 消失，bob 的還在
        alerts = (await session.execute(select(Alert))).scalars().all()
        assert len(alerts) == 1
        assert alerts[0].id == bob_ids["alert_id"]


# ---------------------------------------------------------------------------
# Demo user 保護守備（給未來 admin DELETE endpoint）
# ---------------------------------------------------------------------------
async def test_delete_demo_user_should_be_protected() -> None:
    """守備 + docstring 提醒：未來若加 admin DELETE /users 端點，
    必須在 endpoint 層加 `if user.username == 'demo': raise 403` 守備。

    理由：
    1. demo user 是 reset_db.py / seed_db.py 的固定帳號（架構書 §5.2）。
    2. 不慎刪除會讓整個 demo 環境崩潰（pond/reading/alert 全 cascade 消失），
       且後續 API 呼叫會走 503 DEMO_USER_NOT_SEEDED 路徑。
    3. cascade 本身正確（前面三個測試守護），這裡是 **業務層保護**：
       資料完整性靠 cascade，業務邏輯安全靠 endpoint 守備。

    本測試以**xfail 占位**方式留待未來實作 admin DELETE 時把 xfail 拿掉
    + 加實際 API 呼叫斷言。

    TODO(future-admin-delete): 加 DELETE /users/{id} 後改為實際測試。
    """
    pytest.xfail("Placeholder: admin DELETE endpoint 尚未實作；未來實作時必須加 demo user 保護守備")
