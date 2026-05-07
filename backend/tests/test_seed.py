"""seed_db / reset_db 測試。

驗證項目：
1. seed 建立 1 user + 3 ponds + 預期數量 readings
2. 所有 readings.source 都是 SIMULATOR
3. 重複呼叫 seed 應 raise（D1=A）
4. readings 符合日週期（區間平均，避免單點 flaky）
5. reset(prod) 必須 raise，不執行任何破壞
6. reset(--no-seed) 完成後表存在但 user 為 0
"""

from __future__ import annotations

from datetime import UTC, time

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app import seed_db
from app.models import Pond, Reading, ReadingSource, User
from app.reset_db import ProdResetForbiddenError, reset
from app.seed_db import SeedResult, seed


async def test_seed_creates_user(db_session: AsyncSession) -> None:
    """執行 seed 後 DB 應有 1 個 username='demo' 的 user。"""
    result = await seed(db_session)
    assert isinstance(result, SeedResult)
    users = (await db_session.execute(select(User))).scalars().all()
    assert len(users) == 1
    assert users[0].username == "demo"
    assert result.user_id == users[0].id


async def test_seed_creates_three_ponds(db_session: AsyncSession) -> None:
    """應建立 3 個池：A 白蝦 / B 吳郭魚 / C 金目鱸。"""
    await seed(db_session)
    ponds = (await db_session.execute(select(Pond).order_by(Pond.id))).scalars().all()
    assert len(ponds) == 3
    species_codes = [p.species.value for p in ponds]
    assert species_codes == ["white_shrimp", "tilapia", "sea_bass"]
    names = [p.name for p in ponds]
    assert names == ["A 池", "B 池", "C 池"]


async def test_seed_readings_count_per_pond(db_session: AsyncSession) -> None:
    """A、B 池 7 天 × 144/day = 1008 筆；C 池 5 天 = 720 筆。"""
    await seed(db_session)
    counts = dict(
        (
            await db_session.execute(
                select(Reading.pond_id, func.count()).group_by(Reading.pond_id)
            )
        ).all()
    )
    assert sorted(counts.values()) == [720, 1008, 1008]


async def test_seed_readings_source_is_simulator(db_session: AsyncSession) -> None:
    """所有 seed 出的 reading.source 必須是 SIMULATOR（架構書 §5.2）。"""
    await seed(db_session)
    sources = set((await db_session.execute(select(Reading.source))).scalars().all())
    assert sources == {ReadingSource.SIMULATOR}


async def test_seed_idempotency_raises(db_session: AsyncSession) -> None:
    """D1=A：第二次呼叫 seed 應 raise，提示用戶改用 reset_db。"""
    await seed(db_session)
    with pytest.raises(RuntimeError, match="reset_db"):
        await seed(db_session)


async def test_seed_readings_follow_diurnal_cycle(db_session: AsyncSession) -> None:
    """區間平均比較：凌晨 02-06 的 DO 平均應明顯低於下午 13-17 的 DO 平均。

    阿恩指定：差距至少 1.5 mg/L。用區間平均避免單點隨機 noise 造成 flaky。
    LOCAL_TZ=UTC+8，所以 local 02:00=UTC 18:00、local 17:00=UTC 09:00。
    用 measured_at 的 UTC 小時轉 local 小時來篩選。
    """
    await seed(db_session)
    # 拿 A 池（白蝦）的所有 readings
    pond_a = (await db_session.execute(select(Pond).where(Pond.name == "A 池"))).scalar_one()
    readings = (
        (await db_session.execute(select(Reading).where(Reading.pond_id == pond_a.id)))
        .scalars()
        .all()
    )

    night_dos: list[float] = []  # local 02:00-06:00
    day_dos: list[float] = []  # local 13:00-17:00
    for r in readings:
        # measured_at 帶 tzinfo 應為 UTC
        utc = r.measured_at.replace(tzinfo=UTC) if r.measured_at.tzinfo is None else r.measured_at
        from simulator.profiles import LOCAL_TZ

        local_hour = utc.astimezone(LOCAL_TZ).time()
        if time(2, 0) <= local_hour < time(6, 0):
            night_dos.append(r.do_mg_l)
        elif time(13, 0) <= local_hour < time(17, 0):
            day_dos.append(r.do_mg_l)

    # 7 天 × 4 小時 × 6 (10 分鐘一筆) = 168 筆 per 區間，樣本足夠
    assert len(night_dos) > 100, f"night samples too few: {len(night_dos)}"
    assert len(day_dos) > 100, f"day samples too few: {len(day_dos)}"
    night_mean = sum(night_dos) / len(night_dos)
    day_mean = sum(day_dos) / len(day_dos)
    diff = day_mean - night_mean
    assert diff >= 1.5, (
        f"日週期不足：day_mean={day_mean:.2f}, night_mean={night_mean:.2f}, diff={diff:.2f}"
    )


async def test_reset_refuses_prod(
    test_engine: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """settings.app_env='prod' 時 reset 必須 raise，不執行任何 drop。"""
    from app import config as app_config

    monkeypatch.setattr(app_config.settings, "app_env", "prod")
    # 順便讓 reset_db 模組看到的 settings 也是同一個（singleton）
    from app import reset_db as reset_db_mod

    monkeypatch.setattr(reset_db_mod.settings, "app_env", "prod")

    with pytest.raises(ProdResetForbiddenError):
        await reset(test_engine, with_seed=False)


async def test_reset_with_no_seed_creates_empty_tables(
    test_engine: AsyncEngine,
) -> None:
    """reset(--no-seed) 後表存在但 user 為 0。"""
    result = await reset(test_engine, with_seed=False)
    assert result is None

    # 用同個 engine 開 session 驗證
    from sqlalchemy.ext.asyncio import async_sessionmaker

    factory = async_sessionmaker(test_engine, expire_on_commit=False)
    async with factory() as session:
        users = (await session.execute(select(User))).scalars().all()
        assert users == []


async def test_reset_with_seed_creates_demo_data(
    test_engine: AsyncEngine,
) -> None:
    """reset() 預設 with_seed=True，回傳 SeedResult。"""
    result = await reset(test_engine, with_seed=True)
    assert isinstance(result, SeedResult)
    assert len(result.pond_ids) == 3
    assert result.readings_count == 1008 + 1008 + 720


async def test_reset_db_idempotent_on_seeded_db(test_engine: AsyncEngine) -> None:
    """T2.5 edge case：reset() 在已 seed 過的 DB 上重複跑（dev DX 守備）。

    業務情境：dev 改 schema 後重複 reset_db。第一次 reset 灌資料，
    第二次再 reset 應不出錯（drop_all 容忍 + create_all 冪等 + seed 從零開始）。
    """
    # 第一次 reset → 灌 demo 資料
    result1 = await reset(test_engine, with_seed=True)
    assert isinstance(result1, SeedResult)
    assert len(result1.pond_ids) == 3

    # 第二次 reset → 同樣成功，pond_ids 應重新從 1 開始（drop 後 sqlite autoincrement 重置）
    result2 = await reset(test_engine, with_seed=True)
    assert isinstance(result2, SeedResult)
    assert len(result2.pond_ids) == 3
    assert result2.readings_count == result1.readings_count


def test_seed_module_exports() -> None:
    """SeedResult 應從 app.seed_db 公開可 import（T2 整合測試會用）。"""
    assert "SeedResult" in seed_db.__all__
    assert "seed" in seed_db.__all__
