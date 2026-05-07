"""GET /ponds/{id}/latest endpoint 測試（T2.3）。"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.models import Pond, PondStatus, Reading, ReadingSource, Species, User


async def _create_pond_via_api(client: AsyncClient, name: str = "T2.3 池") -> int:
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


async def _seed_readings(
    test_engine: AsyncEngine,
    pond_id: int,
    points: list[tuple[datetime, float]],
    *,
    ph: float = 7.9,
    temp_c: float = 28.0,
) -> None:
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        for t, do in points:
            session.add(
                Reading(
                    pond_id=pond_id,
                    measured_at=t,
                    do_mg_l=do,
                    ph=ph,
                    temp_c=temp_c,
                    salinity_ppt=None,
                    source=ReadingSource.SIMULATOR,
                )
            )
        await session.commit()


# ---------------------------------------------------------------------------
async def test_latest_no_readings_returns_200_with_nulls(
    client_with_demo_user: AsyncClient,
) -> None:
    """資源存在但無數據：200 + 全 null（與 404 語意明確區分）。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/latest")
    assert resp.status_code == 200
    body = resp.json()
    assert body["pond_id"] == pond_id
    assert body["measured_at"] is None
    assert body["metrics"] == {"do_mg_l": None, "ph": None, "temp_c": None}
    assert body["status"]["level"] is None
    assert body["status"]["do_trend"] is None
    assert body["status"]["predicted_do_30min"] is None
    assert body["status"]["warnings"] == []


async def test_latest_one_reading_returns_metrics_but_null_predictions(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """單筆 reading：metrics 有值；trend / predicted 都 null。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    now = datetime.now(UTC)
    await _seed_readings(test_engine, pond_id, [(now - timedelta(minutes=5), 5.5)])

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/latest")
    assert resp.status_code == 200
    body = resp.json()
    assert body["metrics"]["do_mg_l"] == 5.5
    assert body["status"]["level"] == "normal"  # 5.5 >= 4.0
    assert body["status"]["do_trend"] is None  # < 2 筆
    assert body["status"]["predicted_do_30min"] is None  # < 2 筆


async def test_latest_full_data_returns_normal_status(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """正常範圍資料 + 上升趨勢：level=normal、trend=rising、predicted ≈ ?"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    now = datetime.now(UTC)
    # 4 筆，DO 從 5.0 漸升到 6.0
    await _seed_readings(
        test_engine,
        pond_id,
        [
            (now - timedelta(minutes=20), 5.0),
            (now - timedelta(minutes=15), 5.3),
            (now - timedelta(minutes=10), 5.7),
            (now - timedelta(minutes=5), 6.0),
        ],
    )

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/latest")
    assert resp.status_code == 200
    body = resp.json()
    assert body["metrics"]["do_mg_l"] == 6.0
    assert body["status"]["level"] == "normal"
    # 過去 15min 平均 ≈ 5.33，最後 6.0，diff +0.67 > 0.3 → rising
    assert body["status"]["do_trend"] == "rising"
    # 預測值非 null（slope > 0）
    assert body["status"]["predicted_do_30min"] is not None
    assert body["status"]["predicted_do_30min"] > 6.0


async def test_latest_low_do_returns_critical(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """最後一筆 DO=2.5：level=critical（< 3.0 門檻）。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    now = datetime.now(UTC)
    await _seed_readings(
        test_engine,
        pond_id,
        [
            (now - timedelta(minutes=10), 4.0),
            (now - timedelta(minutes=5), 3.0),
            (now - timedelta(minutes=1), 2.5),
        ],
    )

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/latest")
    body = resp.json()
    assert body["status"]["level"] == "critical"
    assert body["status"]["do_trend"] == "falling"


async def test_latest_404_for_other_user_pond(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """IDOR：他人池 GET /latest 應 404。"""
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
        await session.commit()
        alice_pond_id = pond.id

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{alice_pond_id}/latest")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "POND_NOT_FOUND"


# ---------------------------------------------------------------------------
# T2.4：alerts table 整合
# ---------------------------------------------------------------------------
async def test_latest_status_level_uses_open_alerts_max(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """有 open critical alert 時，status.level=critical（即使最後 reading DO=normal）。

    這驗證 T2.4 整合：level 改讀 alerts table，不再單純依 DO-only 規則。
    """
    pond_id = await _create_pond_via_api(client_with_demo_user)
    now = datetime.now(UTC)
    # 最後一筆 DO=7.0 normal，但 alerts table 有 open critical → level=critical
    await _seed_readings(test_engine, pond_id, [(now - timedelta(minutes=1), 7.0)])

    # 直接 seed 一個未 resolve 的 critical alert
    from app.models import Alert, AlertCategory, AlertLevel

    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        session.add(
            Alert(
                pond_id=pond_id,
                triggered_at=now - timedelta(minutes=10),
                level=AlertLevel.CRITICAL,
                category=AlertCategory.DO_CRITICAL,
                message="legacy critical",
                metric_snapshot={},
            )
        )
        await session.commit()

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/latest")
    body = resp.json()
    assert body["status"]["level"] == "critical", "open critical 應蓋過 DO-only normal"
    assert "do_critical" in body["status"]["warnings"]


async def test_latest_warnings_lists_open_alert_categories(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """status.warnings 列出當前 open alerts 的 category；resolved 的不列。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    now = datetime.now(UTC)
    await _seed_readings(test_engine, pond_id, [(now - timedelta(minutes=1), 5.0)])

    from app.models import Alert, AlertCategory, AlertLevel

    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        # 1 個 open + 1 個 resolved
        session.add_all(
            [
                Alert(
                    pond_id=pond_id,
                    triggered_at=now - timedelta(minutes=10),
                    level=AlertLevel.WARNING,
                    category=AlertCategory.PH_ABNORMAL,
                    message="open ph",
                    metric_snapshot={},
                ),
                Alert(
                    pond_id=pond_id,
                    triggered_at=now - timedelta(minutes=20),
                    level=AlertLevel.WARNING,
                    category=AlertCategory.TEMP_HIGH,
                    message="resolved temp",
                    metric_snapshot={},
                    resolved_at=now - timedelta(minutes=5),
                ),
            ]
        )
        await session.commit()

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/latest")
    body = resp.json()
    assert body["status"]["warnings"] == ["ph_abnormal"]
    # 沒 critical 但有 warning → level=warning
    assert body["status"]["level"] == "warning"


async def test_latest_warnings_remove_after_alert_resolved(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """T2.5 edge case：alert resolve 後 /latest warnings 即時反映。

    守護「resolve → 同 transaction 內 latest 立即不含該 category」的
    一致性。前端輪詢 /latest 期望看到 resolve 立即生效。
    """
    pond_id = await _create_pond_via_api(client_with_demo_user)
    now = datetime.now(UTC)
    await _seed_readings(test_engine, pond_id, [(now - timedelta(minutes=1), 5.0)])

    from app.models import Alert, AlertCategory, AlertLevel

    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        alert = Alert(
            pond_id=pond_id,
            triggered_at=now - timedelta(minutes=10),
            level=AlertLevel.WARNING,
            category=AlertCategory.PH_ABNORMAL,
            message="resolve test",
            metric_snapshot={},
        )
        session.add(alert)
        await session.commit()
        alert_id = alert.id

    # resolve 前：warnings 含 ph_abnormal
    pre = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/latest")
    assert "ph_abnormal" in pre.json()["status"]["warnings"]

    # resolve
    resolve_resp = await client_with_demo_user.post(f"/api/v1/alerts/{alert_id}/resolve")
    assert resolve_resp.status_code == 200

    # resolve 後：warnings 不再含 ph_abnormal
    post = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/latest")
    assert "ph_abnormal" not in post.json()["status"]["warnings"]


async def test_latest_404_envelope_format(
    client_with_demo_user: AsyncClient,
) -> None:
    """守 envelope 格式：404 不該是預設 detail。"""
    resp = await client_with_demo_user.get("/api/v1/ponds/9999/latest")
    assert resp.status_code == 404
    body = resp.json()
    assert "error" in body
    assert "detail" not in body
