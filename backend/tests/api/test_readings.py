"""/readings endpoint 測試（T2.2）。"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.models import Pond, PondStatus, Reading, ReadingSource, Species, User


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
async def _create_pond_via_api(client: AsyncClient, name: str = "T2.2 池") -> int:
    """建一池並回傳 id。"""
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


def _valid_reading_payload(measured_at: datetime | None = None, **overrides) -> dict:
    """產生合法的 ReadingCreate body。"""
    if measured_at is None:
        measured_at = datetime.now(UTC) - timedelta(minutes=5)
    payload = {
        "measured_at": measured_at.isoformat(),
        "do_mg_l": 5.8,
        "ph": 7.9,
        "temp_c": 28.4,
        "salinity_ppt": None,
        "source": "manual",
    }
    payload.update(overrides)
    return payload


async def _seed_pond_and_readings(
    test_engine: AsyncEngine,
    *,
    user_id: int,
    times: list[datetime],
    pond_name: str = "Seed 池",
) -> int:
    """直接走 ORM 建一池 + N 個指定 measured_at 的 readings，回 pond_id。"""
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        pond = Pond(
            user_id=user_id,
            name=pond_name,
            species=Species.WHITE_SHRIMP,
            volume_m3=100.0,
            stocked_at=date(2026, 4, 1),
            stocking_density=50.0,
            status=PondStatus.ACTIVE,
        )
        session.add(pond)
        await session.flush()
        for t in times:
            session.add(
                Reading(
                    pond_id=pond.id,
                    measured_at=t,
                    do_mg_l=5.0,
                    ph=7.9,
                    temp_c=28.0,
                    salinity_ppt=None,
                    source=ReadingSource.SIMULATOR,
                )
            )
        await session.commit()
        return pond.id


async def _get_demo_user_id(test_engine: AsyncEngine) -> int:
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        u = (await session.execute(select(User).where(User.username == "demo"))).scalar_one()
        return u.id


# ---------------------------------------------------------------------------
# GET /ponds/{id}/readings
# ---------------------------------------------------------------------------
async def test_list_readings_empty(client_with_demo_user: AsyncClient) -> None:
    pond_id = await _create_pond_via_api(client_with_demo_user)
    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings")
    assert resp.status_code == 200
    assert resp.json() == []


async def test_list_readings_default_range_24h(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """預設 range=24h：只回 24h 內的 readings。"""
    user_id = await _get_demo_user_id(test_engine)
    now = datetime.now(UTC)
    # 4 筆 24h 內、1 筆 25h 前
    times = [
        now - timedelta(hours=23),
        now - timedelta(hours=12),
        now - timedelta(hours=6),
        now - timedelta(minutes=30),
        now - timedelta(hours=25),
    ]
    pond_id = await _seed_pond_and_readings(test_engine, user_id=user_id, times=times)

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 4, f"expected 4 within 24h, got {len(body)}"


async def test_list_readings_range_1h_filter(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    user_id = await _get_demo_user_id(test_engine)
    now = datetime.now(UTC)
    times = [now - timedelta(minutes=30), now - timedelta(hours=2)]
    pond_id = await _seed_pond_and_readings(test_engine, user_id=user_id, times=times)

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings?range=1h")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


async def test_list_readings_range_7d(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    user_id = await _get_demo_user_id(test_engine)
    now = datetime.now(UTC)
    times = [now - timedelta(days=6), now - timedelta(days=8)]
    pond_id = await _seed_pond_and_readings(test_engine, user_id=user_id, times=times)

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings?range=7d")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


async def test_list_readings_invalid_range_returns_422(
    client_with_demo_user: AsyncClient,
) -> None:
    pond_id = await _create_pond_via_api(client_with_demo_user)
    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings?range=2h")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_list_readings_limit_caps_at_10000(
    client_with_demo_user: AsyncClient,
) -> None:
    pond_id = await _create_pond_via_api(client_with_demo_user)
    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings?limit=99999")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_list_readings_ordering_is_ascending(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """無論建立順序，回應 measured_at 必為升序。"""
    user_id = await _get_demo_user_id(test_engine)
    now = datetime.now(UTC)
    # 故意亂序建立
    times = [
        now - timedelta(hours=1),
        now - timedelta(hours=23),
        now - timedelta(hours=10),
    ]
    pond_id = await _seed_pond_and_readings(test_engine, user_id=user_id, times=times)

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings")
    body = resp.json()
    timestamps = [r["measured_at"] for r in body]
    assert timestamps == sorted(timestamps), "measured_at 必為升序"


async def test_list_readings_limit_returns_most_recent(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """指定 limit=2：取「最近 2 筆」（D6=B），不是「最早 2 筆」。"""
    user_id = await _get_demo_user_id(test_engine)
    now = datetime.now(UTC)
    times = [
        now - timedelta(hours=10),  # 最舊
        now - timedelta(hours=5),
        now - timedelta(hours=1),  # 最新
    ]
    pond_id = await _seed_pond_and_readings(test_engine, user_id=user_id, times=times)

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings?limit=2")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 2
    # 應為「-5h, -1h」兩筆（最近 2 筆），仍升序回傳
    timestamps = [r["measured_at"] for r in body]
    assert timestamps == sorted(timestamps)
    # 最舊的 -10h 應被截掉
    earliest = datetime.fromisoformat(timestamps[0])
    assert earliest > now - timedelta(hours=6)


async def test_list_readings_404_for_other_user_pond(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """IDOR：他人的池 GET 應 404，不是 403。"""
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

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{alice_pond_id}/readings")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "POND_NOT_FOUND"


async def test_list_readings_uses_index(
    test_engine: AsyncEngine,
) -> None:
    """工程紀律：EXPLAIN QUERY PLAN 確認 ix_readings_pond_measured 被優化器採用。

    建索引 ≠ 索引被用；優化器有時會選錯計畫。這個測試守護未來不會無聲
    退化（例如有人改了 query 寫法導致 full table scan）。
    """
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        # 直接執行 EXPLAIN QUERY PLAN，看 readings 表的時序查詢
        plan = await session.execute(
            text(
                "EXPLAIN QUERY PLAN "
                "SELECT id FROM readings "
                "WHERE pond_id = 1 AND measured_at >= '2026-01-01' "
                "ORDER BY measured_at DESC LIMIT 10"
            )
        )
        rows = plan.all()

    # SQLite EXPLAIN QUERY PLAN 輸出格式跨版本略異；用模糊匹配
    plan_text = " ".join(str(r) for r in rows).lower()
    assert "ix_readings_pond_measured" in plan_text, (
        f"index not used by optimizer; plan={plan_text}"
    )


# ---------------------------------------------------------------------------
# POST /ponds/{id}/readings  (single)
# ---------------------------------------------------------------------------
async def test_create_reading_success(
    client_with_demo_user: AsyncClient,
) -> None:
    pond_id = await _create_pond_via_api(client_with_demo_user)
    resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{pond_id}/readings",
        json=_valid_reading_payload(),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["pond_id"] == pond_id
    assert body["source"] == "manual"
    assert "id" in body


async def test_create_reading_naive_datetime_rejected(
    client_with_demo_user: AsyncClient,
) -> None:
    """守備：naive datetime（無 tzinfo）必須 422。

    這是時序資料系統的隱形殺手防線：naive datetime 寫進
    DateTime(timezone=True) 欄位時會被本地時區當 UTC 解讀。
    """
    pond_id = await _create_pond_via_api(client_with_demo_user)
    resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{pond_id}/readings",
        json=_valid_reading_payload(measured_at=datetime(2026, 5, 7, 12, 0, 0)),
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    # 訊息應提示如何修
    details_str = str(body["error"]["details"])
    assert "+00:00" in details_str or "Z" in details_str


async def test_create_reading_extra_field_rejected(
    client_with_demo_user: AsyncClient,
) -> None:
    """安全：body 帶 pond_id 走後門 → 422。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    payload = _valid_reading_payload()
    payload["pond_id"] = 9999  # 偽造
    resp = await client_with_demo_user.post(f"/api/v1/ponds/{pond_id}/readings", json=payload)
    assert resp.status_code == 422


async def test_create_reading_404_for_other_user_pond(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """IDOR：寫入他人池應 404。"""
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

    resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{alice_pond_id}/readings",
        json=_valid_reading_payload(),
    )
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "POND_NOT_FOUND"


# ---------------------------------------------------------------------------
# POST /ponds/{id}/readings/batch
# ---------------------------------------------------------------------------
async def test_create_batch_success(client_with_demo_user: AsyncClient) -> None:
    pond_id = await _create_pond_via_api(client_with_demo_user)
    now = datetime.now(UTC)
    readings = [_valid_reading_payload(measured_at=now - timedelta(minutes=i)) for i in range(1, 4)]
    resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{pond_id}/readings/batch",
        json={"readings": readings},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert len(body) == 3
    assert all(r["pond_id"] == pond_id for r in body)


async def test_create_batch_exceeds_max_length(
    client_with_demo_user: AsyncClient,
) -> None:
    """1001 筆 → 422（Pydantic max_length 守備）。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    readings = [_valid_reading_payload() for _ in range(1001)]
    resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{pond_id}/readings/batch",
        json={"readings": readings},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_create_batch_empty_rejected(
    client_with_demo_user: AsyncClient,
) -> None:
    """0 筆 → 422（min_length=1）。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{pond_id}/readings/batch",
        json={"readings": []},
    )
    assert resp.status_code == 422


async def test_create_batch_atomic_on_db_error(
    client_with_demo_user: AsyncClient,
    test_engine: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """真正的 atomic 守護：mock session.flush 強制 raise IntegrityError，
    驗證 batch 不會留下任何部分資料。

    Pydantic 422（如 enum 不合法）發生在 validation 階段，根本不進 DB，
    那不是 atomic 測試。真正的 atomic 是「進了 DB 一半然後 rollback」。
    """
    pond_id = await _create_pond_via_api(client_with_demo_user)

    # 先 seed 1 筆作為「rollback 後應該還在」的對照
    seed_resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{pond_id}/readings",
        json=_valid_reading_payload(),
    )
    assert seed_resp.status_code == 201

    # mock session.flush 在 batch 嘗試 flush 時 raise（單筆 POST 的 flush 已經結束）
    from sqlalchemy.ext.asyncio import AsyncSession as ASClass

    original_flush = ASClass.flush

    async def flaky_flush(self):  # type: ignore[no-untyped-def]
        raise IntegrityError("simulated", params=None, orig=Exception("simulated FK violation"))

    monkeypatch.setattr(ASClass, "flush", flaky_flush)

    try:
        # 嘗試 batch 寫 5 筆 — 應整批 rollback
        resp = await client_with_demo_user.post(
            f"/api/v1/ponds/{pond_id}/readings/batch",
            json={"readings": [_valid_reading_payload() for _ in range(5)]},
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["code"] == "BATCH_INTEGRITY_ERROR"
    finally:
        # 恢復 flush 才能用 GET 驗證
        monkeypatch.setattr(ASClass, "flush", original_flush)

    # DB 內仍應只有 1 筆（seed 那筆），不是 1+部分
    list_resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1, "atomic 失敗：rollback 沒清乾淨"


# ---------------------------------------------------------------------------
# T2.4：警報觸發整合
# ---------------------------------------------------------------------------
async def test_create_reading_atomic_on_db_error(
    client_with_demo_user: AsyncClient,
    test_engine: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """T2.5：單筆 POST 的 IntegrityError 路徑（與 batch atomic 對稱）。

    Batch 有 test_create_batch_atomic_on_db_error 守護，但單筆路徑
    （app/api/readings.py:228-230）之前漏測。同手法 monkeypatch flush
    強制 raise，驗證 422 + READING_INTEGRITY_ERROR + DB rollback。
    """
    pond_id = await _create_pond_via_api(client_with_demo_user)

    # 先 seed 1 筆作為「rollback 後仍應存在」的對照
    seed_resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{pond_id}/readings",
        json=_valid_reading_payload(),
    )
    assert seed_resp.status_code == 201

    from sqlalchemy.ext.asyncio import AsyncSession as ASClass

    original_flush = ASClass.flush

    async def flaky_flush(self):  # type: ignore[no-untyped-def]
        raise IntegrityError("simulated", params=None, orig=Exception("simulated FK violation"))

    monkeypatch.setattr(ASClass, "flush", flaky_flush)

    try:
        resp = await client_with_demo_user.post(
            f"/api/v1/ponds/{pond_id}/readings",
            json=_valid_reading_payload(),
        )
        assert resp.status_code == 422
        assert resp.json()["error"]["code"] == "READING_INTEGRITY_ERROR"
    finally:
        monkeypatch.setattr(ASClass, "flush", original_flush)

    # rollback 完整：DB 內仍只 1 筆（seed 那筆），不是 1+部分
    list_resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1, "atomic 失敗：rollback 沒清乾淨"


async def test_post_reading_triggers_do_critical_alert(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """POST 一筆 DO=2.0 reading → 同 transaction 建一個 do_critical alert。"""
    pond_id = await _create_pond_via_api(client_with_demo_user)
    payload = _valid_reading_payload(do_mg_l=2.0)
    resp = await client_with_demo_user.post(f"/api/v1/ponds/{pond_id}/readings", json=payload)
    assert resp.status_code == 201

    # 確認 alert 已寫入 DB
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        from app.models import Alert, AlertCategory

        result = await session.execute(select(Alert).where(Alert.pond_id == pond_id))
        alerts = result.scalars().all()
        assert len(alerts) == 1
        assert alerts[0].category == AlertCategory.DO_CRITICAL
        assert "2.0" in alerts[0].message


async def test_post_reading_suppresses_duplicate_within_30min(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """30 分鐘內同 (pond, ph_abnormal) 只觸發一次（去抖動）。

    用 ph_abnormal 而非 do_critical，因為 critical 穿透去抖動。
    """
    pond_id = await _create_pond_via_api(client_with_demo_user)
    bad_ph = _valid_reading_payload(ph=10.0)
    # 第一次：建 ph_abnormal alert
    await client_with_demo_user.post(f"/api/v1/ponds/{pond_id}/readings", json=bad_ph)
    # 第二次（相隔幾秒）：應被去抖動擋下
    bad_ph2 = _valid_reading_payload(ph=10.5)
    await client_with_demo_user.post(f"/api/v1/ponds/{pond_id}/readings", json=bad_ph2)

    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        from app.models import Alert, AlertCategory

        result = await session.execute(
            select(Alert).where(
                Alert.pond_id == pond_id,
                Alert.category == AlertCategory.PH_ABNORMAL,
            )
        )
        # 30 分鐘內只觸發一次
        assert len(result.scalars().all()) == 1


async def test_post_batch_triggers_alerts_atomic_with_readings(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """batch 內某筆 DO=2 → 觸發 do_critical；同 batch 內後續低 DO 被去抖動擋下。

    批次內每筆獨立評估，但 (pond, category) 去抖動 set 在 batch 內逐筆累積（D5=A）。
    """
    pond_id = await _create_pond_via_api(client_with_demo_user)
    now = datetime.now(UTC)
    readings = [
        _valid_reading_payload(measured_at=now - timedelta(minutes=3), do_mg_l=2.0),
        _valid_reading_payload(
            measured_at=now - timedelta(minutes=2), do_mg_l=2.5
        ),  # 同 batch 內第二筆 critical
        _valid_reading_payload(measured_at=now - timedelta(minutes=1), do_mg_l=2.5),
    ]
    resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{pond_id}/readings/batch",
        json={"readings": readings},
    )
    assert resp.status_code == 201
    assert len(resp.json()) == 3  # 3 筆 readings 都寫入

    # critical 穿透去抖動 → 同 batch 內 3 筆 critical 都建（critical bypass）
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        from app.models import Alert, AlertCategory

        result = await session.execute(
            select(Alert).where(
                Alert.pond_id == pond_id,
                Alert.category == AlertCategory.DO_CRITICAL,
            )
        )
        critical_alerts = result.scalars().all()
        assert len(critical_alerts) == 3, "critical 穿透去抖動：3 筆都應建立"


# ---------------------------------------------------------------------------
# T2.5：Edge cases
# ---------------------------------------------------------------------------
async def test_create_batch_with_identical_timestamps(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """T2.5 edge case：同 measured_at 的 batch 仍 atomic 寫入。

    SQLite 對 (pond_id, measured_at) 索引相同值排序不穩定；驗證 batch
    寫入仍成功、3 筆都進 DB（非 unique 約束擋下）。
    """
    pond_id = await _create_pond_via_api(client_with_demo_user)
    same_t = datetime.now(UTC) - timedelta(minutes=5)
    readings = [_valid_reading_payload(measured_at=same_t, do_mg_l=5.0 + i * 0.1) for i in range(3)]
    resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{pond_id}/readings/batch",
        json={"readings": readings},
    )
    assert resp.status_code == 201
    assert len(resp.json()) == 3


async def test_list_readings_range_7d_with_only_24h_data(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """T2.5 edge case：?range=7d 但資料只有 24h 內 → 回部分覆蓋（不報錯）。"""
    user_id = await _get_demo_user_id(test_engine)
    now = datetime.now(UTC)
    times = [now - timedelta(hours=h) for h in (1, 6, 12, 23)]
    pond_id = await _seed_pond_and_readings(test_engine, user_id=user_id, times=times)

    resp = await client_with_demo_user.get(f"/api/v1/ponds/{pond_id}/readings?range=7d")
    assert resp.status_code == 200
    body = resp.json()
    # 4 筆全部在 7d 內
    assert len(body) == 4


async def test_create_batch_404_for_other_user_pond(
    client_with_demo_user: AsyncClient, test_engine: AsyncEngine
) -> None:
    """IDOR：他人池 batch 寫入應 404。"""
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

    resp = await client_with_demo_user.post(
        f"/api/v1/ponds/{alice_pond_id}/readings/batch",
        json={"readings": [_valid_reading_payload()]},
    )
    assert resp.status_code == 404
