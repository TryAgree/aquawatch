"""/alerts CRUD 測試（T2.4）。"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.models import (
    Alert,
    AlertCategory,
    AlertLevel,
    Pond,
    PondStatus,
    Species,
    User,
)


async def _create_pond_via_api(client: AsyncClient, name: str = "Alerts 池") -> int:
    payload = {
        "name": name,
        "species": "white_shrimp",
        "volume_m3": 100.0,
        "stocked_at": "2026-04-01",
        "stocking_density": 50.0,
        "status": "active",
    }
    resp = await client.post("/api/v1/ponds", json=payload)
    assert resp.status_code == 201
    return resp.json()["id"]


async def _seed_alert(
    test_engine: AsyncEngine,
    *,
    pond_id: int,
    category: AlertCategory = AlertCategory.DO_CRITICAL,
    level: AlertLevel = AlertLevel.CRITICAL,
    triggered_at: datetime | None = None,
    resolved: bool = False,
) -> int:
    """直接走 ORM 建一個 alert，回 alert id。"""
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        alert = Alert(
            pond_id=pond_id,
            triggered_at=triggered_at or datetime.now(UTC),
            level=level,
            category=category,
            message=f"{category.value} test",
            metric_snapshot={"do_mg_l": 2.5, "ph": 7.9, "temp_c": 28.0},
            resolved_at=datetime.now(UTC) if resolved else None,
        )
        session.add(alert)
        await session.commit()
        return alert.id


async def _create_alice_pond_with_alert(
    test_engine: AsyncEngine,
) -> int:
    """建一個 alice 的池 + 一個 alert，回 alert id（給 IDOR 測試用）。"""
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        alice = User(username="alice")
        session.add(alice)
        await session.flush()
        pond = Pond(
            user_id=alice.id,
            name="Alice 池",
            species=Species.TILAPIA,
            volume_m3=50.0,
            stocked_at=date(2026, 4, 1),
            stocking_density=20.0,
            status=PondStatus.ACTIVE,
        )
        session.add(pond)
        await session.flush()
        alert = Alert(
            pond_id=pond.id,
            triggered_at=datetime.now(UTC),
            level=AlertLevel.CRITICAL,
            category=AlertCategory.DO_CRITICAL,
            message="alice's alert",
            metric_snapshot={},
        )
        session.add(alert)
        await session.commit()
        return alert.id


# ---------------------------------------------------------------------------
# GET /alerts
# ---------------------------------------------------------------------------
async def test_list_alerts_default_open(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """預設 status=open：只回未處理的。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    await _seed_alert(test_engine, pond_id=pond_id, resolved=False)
    await _seed_alert(
        test_engine, pond_id=pond_id, category=AlertCategory.PH_ABNORMAL, resolved=True
    )

    resp = await client_with_demo_user.get("/api/v1/alerts")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["resolved_at"] is None


async def test_list_alerts_status_all_includes_resolved(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    pond_id = await _create_pond_via_api(client_with_demo_user)
    await _seed_alert(test_engine, pond_id=pond_id, resolved=False)
    await _seed_alert(
        test_engine, pond_id=pond_id, category=AlertCategory.PH_ABNORMAL, resolved=True
    )

    resp = await client_with_demo_user.get("/api/v1/alerts?status=all")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


async def test_list_alerts_filter_by_level(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    pond_id = await _create_pond_via_api(client_with_demo_user)
    await _seed_alert(test_engine, pond_id=pond_id, level=AlertLevel.CRITICAL)
    await _seed_alert(
        test_engine,
        pond_id=pond_id,
        category=AlertCategory.PH_ABNORMAL,
        level=AlertLevel.WARNING,
    )

    resp = await client_with_demo_user.get("/api/v1/alerts?level=critical")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["level"] == "critical"


async def test_list_alerts_filter_by_pond_id(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    pond_a = await _create_pond_via_api(client_with_demo_user, name="A")
    pond_b = await _create_pond_via_api(client_with_demo_user, name="B")
    await _seed_alert(test_engine, pond_id=pond_a)
    await _seed_alert(test_engine, pond_id=pond_b, category=AlertCategory.PH_ABNORMAL)

    resp = await client_with_demo_user.get(f"/api/v1/alerts?pond_id={pond_a}")
    body = resp.json()
    assert len(body) == 1
    assert body[0]["pond_id"] == pond_a


async def test_list_alerts_since_filter(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """?since=<ISO8601> 用於前端輪詢取增量。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    now = datetime.now(UTC)
    await _seed_alert(test_engine, pond_id=pond_id, triggered_at=now - timedelta(hours=2))
    await _seed_alert(
        test_engine,
        pond_id=pond_id,
        category=AlertCategory.PH_ABNORMAL,
        triggered_at=now - timedelta(minutes=5),
    )

    cutoff = (now - timedelta(hours=1)).isoformat()
    # 用 params= 讓 httpx 自動 URL-encode（避免 + 被當空格）
    resp = await client_with_demo_user.get("/api/v1/alerts", params={"since": cutoff})
    body = resp.json()
    assert len(body) == 1
    assert body[0]["category"] == "ph_abnormal"


async def test_list_alerts_user_isolation_idor(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """IDOR：alice 的 alerts 不該出現在 demo 的 list。"""
    await _create_alice_pond_with_alert(test_engine)

    resp = await client_with_demo_user.get("/api/v1/alerts?status=all")
    assert resp.status_code == 200
    assert resp.json() == []


# ---------------------------------------------------------------------------
# POST /alerts/{id}/resolve
# ---------------------------------------------------------------------------
async def test_resolve_alert_success(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    pond_id = await _create_pond_via_api(client_with_demo_user)
    alert_id = await _seed_alert(test_engine, pond_id=pond_id)

    resp = await client_with_demo_user.post(f"/api/v1/alerts/{alert_id}/resolve")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == alert_id
    assert body["resolved_at"] is not None


async def test_resolve_alert_idempotent(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """已 resolved 再 resolve：仍 200，resolved_at 不重設。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    alert_id = await _seed_alert(test_engine, pond_id=pond_id)

    first = await client_with_demo_user.post(f"/api/v1/alerts/{alert_id}/resolve")
    assert first.status_code == 200
    first_resolved_at = first.json()["resolved_at"]

    second = await client_with_demo_user.post(f"/api/v1/alerts/{alert_id}/resolve")
    assert second.status_code == 200
    assert second.json()["resolved_at"] == first_resolved_at, "idempotent: resolved_at 不重設"


async def test_resolve_alert_404_for_other_user(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """IDOR：resolve 他人的 alert 應 404。"""
    alice_alert_id = await _create_alice_pond_with_alert(test_engine)

    resp = await client_with_demo_user.post(f"/api/v1/alerts/{alice_alert_id}/resolve")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "ALERT_NOT_FOUND"


async def test_resolve_alert_404_when_missing(
    client_with_demo_user: AsyncClient,
) -> None:
    resp = await client_with_demo_user.post("/api/v1/alerts/9999/resolve")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "ALERT_NOT_FOUND"
    # 守 envelope
    assert "detail" not in body


# ---------------------------------------------------------------------------
# T2.5：Edge cases
# ---------------------------------------------------------------------------
async def test_alerts_for_pond_with_no_readings(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """T2.5 edge case：池無 readings 但有 manually-seeded alert 仍可查到。

    業務情境：admin 手動標警報 / 從外部系統 import alerts，但 readings
    尚未灌入。守護 GET /alerts 不依賴 readings 存在性。
    """
    pond_id = await _create_pond_via_api(client_with_demo_user)
    alert_id = await _seed_alert(test_engine, pond_id=pond_id)

    resp = await client_with_demo_user.get("/api/v1/alerts")
    body = resp.json()
    assert len(body) == 1
    assert body[0]["id"] == alert_id


async def test_alerts_since_future_returns_empty(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """T2.5 edge case：?since=未來時間 → 200 + []（合法但無資料）。

    守護邊界：since 不該被視為非法輸入；空 list 是正確業務語意。
    """
    pond_id = await _create_pond_via_api(client_with_demo_user)
    await _seed_alert(test_engine, pond_id=pond_id)

    future = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    resp = await client_with_demo_user.get("/api/v1/alerts", params={"since": future})
    assert resp.status_code == 200
    assert resp.json() == []


async def test_resolve_alert_writes_to_db(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """守備：resolve 後 DB 內 resolved_at 真的被設定。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    alert_id = await _seed_alert(test_engine, pond_id=pond_id)
    await client_with_demo_user.post(f"/api/v1/alerts/{alert_id}/resolve")

    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        alert = (await session.execute(select(Alert).where(Alert.id == alert_id))).scalar_one()
        assert alert.resolved_at is not None
