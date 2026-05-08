"""Datetime tz-suffix contract tests（T2.6.1）。

守備：所有 GET endpoint 回應的 datetime 欄位都必須含時區後綴
（`+00:00` 或 `Z`），與 reading.measured_at 的既有契約對齊。

T2.6.1 之前 PondRead.created_at / AlertRead.triggered_at 等沒套
ReadDatetime validator，DB 回讀 SQLite 不附 tzinfo，導致前端拿到的
ISO string tz 行為不一致。本檔守備未來 schema 新增 datetime 欄位
時忘了套 ReadDatetime。
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.models import Alert, AlertCategory, AlertLevel, Pond, PondStatus, Reading, Species, User
from app.models.reading import ReadingSource

# ISO 8601 含時區尾段：+HH:MM / -HH:MM / Z
_TZ_PATTERN = re.compile(r"([+-]\d{2}:\d{2}|Z)$")


def _assert_iso_with_tz(value: str, *, label: str) -> None:
    """斷言 ISO string 含時區後綴。"""
    assert _TZ_PATTERN.search(value), (
        f"{label}={value!r} missing timezone suffix (expected +HH:MM or Z)"
    )


# ---------------------------------------------------------------------------
# Helpers — 直接走 ORM 種資料，不打 API（避免依賴其他 endpoint 的時區行為）
# ---------------------------------------------------------------------------
async def _seed_pond(test_engine: AsyncEngine, user: User) -> int:
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        pond = Pond(
            user_id=user.id,
            name="DT 一致性 池",
            species=Species.WHITE_SHRIMP,
            volume_m3=100.0,
            stocked_at=date(2026, 4, 1),
            stocking_density=50.0,
            status=PondStatus.ACTIVE,
        )
        session.add(pond)
        await session.commit()
        return pond.id


async def _seed_reading(test_engine: AsyncEngine, pond_id: int) -> None:
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        session.add(
            Reading(
                pond_id=pond_id,
                measured_at=datetime.now(UTC),
                do_mg_l=6.0,
                ph=7.8,
                temp_c=28.5,
                salinity_ppt=15.0,
                source=ReadingSource.MANUAL,
            )
        )
        await session.commit()


async def _seed_alert(test_engine: AsyncEngine, pond_id: int, *, resolved: bool = False) -> None:
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        session.add(
            Alert(
                pond_id=pond_id,
                triggered_at=datetime.now(UTC),
                level=AlertLevel.CRITICAL,
                category=AlertCategory.DO_CRITICAL,
                message="DT 一致性測試",
                metric_snapshot={"do_mg_l": 2.5},
                resolved_at=datetime.now(UTC) if resolved else None,
            )
        )
        await session.commit()


async def _get_demo_user(test_engine: AsyncEngine) -> User:
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        from sqlalchemy import select

        res = await session.execute(select(User).where(User.username == "demo"))
        user = res.scalar_one()
        return user


# ---------------------------------------------------------------------------
# Pond.created_at
# ---------------------------------------------------------------------------
async def test_get_ponds_list_created_at_has_tz(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    user = await _get_demo_user(test_engine)
    await _seed_pond(test_engine, user)

    resp = await client_with_demo_user.get("/api/v1/ponds")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) >= 1
    for p in body:
        _assert_iso_with_tz(p["created_at"], label=f"ponds[{p['id']}].created_at")


async def test_get_pond_detail_created_at_has_tz(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    user = await _get_demo_user(test_engine)
    pond_id = await _seed_pond(test_engine, user)

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}")
    assert resp.status_code == 200
    _assert_iso_with_tz(resp.json()["created_at"], label="pond.created_at")


# ---------------------------------------------------------------------------
# Alert.triggered_at / resolved_at
# ---------------------------------------------------------------------------
async def test_get_alerts_triggered_at_has_tz(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    user = await _get_demo_user(test_engine)
    pond_id = await _seed_pond(test_engine, user)
    await _seed_alert(test_engine, pond_id)

    resp = await client_with_demo_user.get("/api/v1/alerts?status=open")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) >= 1
    for a in body:
        _assert_iso_with_tz(a["triggered_at"], label=f"alerts[{a['id']}].triggered_at")
        # resolved_at 為 None 時跳過；非 None 必須含 tz
        if a["resolved_at"] is not None:
            _assert_iso_with_tz(a["resolved_at"], label=f"alerts[{a['id']}].resolved_at")


async def test_resolved_alert_resolved_at_has_tz(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    user = await _get_demo_user(test_engine)
    pond_id = await _seed_pond(test_engine, user)
    await _seed_alert(test_engine, pond_id, resolved=True)

    resp = await client_with_demo_user.get("/api/v1/alerts?status=all")
    assert resp.status_code == 200
    body = resp.json()
    resolved = [a for a in body if a["resolved_at"] is not None]
    assert len(resolved) >= 1
    for a in resolved:
        _assert_iso_with_tz(a["resolved_at"], label=f"alerts[{a['id']}].resolved_at")


# ---------------------------------------------------------------------------
# LatestResponse.measured_at（既有 ReadDatetime，回歸守備）
# ---------------------------------------------------------------------------
async def test_get_latest_measured_at_has_tz_when_present(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    user = await _get_demo_user(test_engine)
    pond_id = await _seed_pond(test_engine, user)
    await _seed_reading(test_engine, pond_id)

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/latest")
    assert resp.status_code == 200
    measured_at = resp.json()["measured_at"]
    assert measured_at is not None
    _assert_iso_with_tz(measured_at, label="latest.measured_at")


# ---------------------------------------------------------------------------
# Reading.measured_at（既有 ReadDatetime，回歸守備）
# ---------------------------------------------------------------------------
async def test_get_readings_measured_at_has_tz(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    user = await _get_demo_user(test_engine)
    pond_id = await _seed_pond(test_engine, user)
    await _seed_reading(test_engine, pond_id)

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) >= 1
    for r in body:
        _assert_iso_with_tz(r["measured_at"], label=f"readings[{r['id']}].measured_at")
