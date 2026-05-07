"""/ponds CRUD endpoint 測試（T2.1）。"""

from __future__ import annotations

from datetime import date

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.models import Pond, PondStatus, Species, User


def _valid_pond_payload(**overrides) -> dict:
    """產生合法的 PondCreate body。"""
    payload = {
        "name": "Test 池",
        "species": "white_shrimp",
        "volume_m3": 100.0,
        "stocked_at": "2026-04-01",
        "stocking_density": 50.0,
        "status": "active",
    }
    payload.update(overrides)
    return payload


# ---------------------------------------------------------------------------
# GET /ponds
# ---------------------------------------------------------------------------
async def test_list_ponds_empty(client_with_demo_user: AsyncClient) -> None:
    """剛建立的 demo user 無池，list 應回 []。"""
    resp = await client_with_demo_user.get("/api/v1/ponds")
    assert resp.status_code == 200
    assert resp.json() == []


async def test_list_ponds_returns_only_current_user_ponds(
    client_with_demo_user: AsyncClient,
    test_engine: AsyncEngine,
) -> None:
    """alice 的池不該出現在 demo 的 list（user 隔離）。"""
    factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        # 建一個 alice + 她的池
        alice = User(username="alice")
        session.add(alice)
        await session.flush()
        session.add(
            Pond(
                user_id=alice.id,
                name="Alice 池",
                species=Species.TILAPIA,
                volume_m3=50.0,
                stocked_at=date(2026, 4, 1),
                stocking_density=20.0,
                status=PondStatus.ACTIVE,
            )
        )
        await session.commit()

    # demo 經由 API 建一池
    create_resp = await client_with_demo_user.post(
        "/api/v1/ponds", json=_valid_pond_payload(name="Demo 池")
    )
    assert create_resp.status_code == 201

    # demo 的 list 只看到自己的
    list_resp = await client_with_demo_user.get("/api/v1/ponds")
    assert list_resp.status_code == 200
    body = list_resp.json()
    assert len(body) == 1
    assert body[0]["name"] == "Demo 池"


# ---------------------------------------------------------------------------
# GET /ponds/{id}
# ---------------------------------------------------------------------------
async def test_get_pond_404_when_missing(client_with_demo_user: AsyncClient) -> None:
    """不存在的 id 應回 404 + envelope。"""
    resp = await client_with_demo_user.get("/api/v1/ponds/9999")
    assert resp.status_code == 404
    body = resp.json()
    assert body == {"error": {"code": "POND_NOT_FOUND", "message": "pond id=9999 not found"}}


async def test_get_pond_404_for_other_user_pond(
    client_with_demo_user: AsyncClient,
    test_engine: AsyncEngine,
) -> None:
    """安全測試（IDOR 防線）：alice 的池對 demo 應該回 404 而非 403。

    原因：回 403 會洩漏「這個 id 存在但你無權」的資訊，讓攻擊者可以
    列舉資源（看到 403 → 知道 id 存在；看到 404 → 不確定是否存在）。
    回 404 對齊「資源不存在」的回應，不洩漏存在性。這是業界 IDOR 防護
    的標準做法，OWASP API Security Top 10 #1（Broken Object Level
    Authorization）的核心對策。
    """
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

    # demo 嘗試讀 alice 的池
    resp = await client_with_demo_user.get(f"/api/v1/ponds/{alice_pond_id}")
    assert resp.status_code == 404, "他人資源必須回 404，不可回 403（避免存在性洩漏）"
    assert resp.json()["error"]["code"] == "POND_NOT_FOUND"


# ---------------------------------------------------------------------------
# POST /ponds
# ---------------------------------------------------------------------------
async def test_create_pond_success(client_with_demo_user: AsyncClient) -> None:
    """合法 body POST → 201 + body 含 id、user_id、created_at。"""
    resp = await client_with_demo_user.post("/api/v1/ponds", json=_valid_pond_payload(name="新池"))
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "新池"
    assert body["species"] == "white_shrimp"
    assert "id" in body
    assert "user_id" in body
    assert "created_at" in body


async def test_create_pond_invalid_species_returns_422(
    client_with_demo_user: AsyncClient,
) -> None:
    """非法 species 應回 422 + VALIDATION_ERROR envelope。"""
    resp = await client_with_demo_user.post(
        "/api/v1/ponds", json=_valid_pond_payload(species="shrimp")
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    # details 應包含原始欄位錯誤資訊
    assert "details" in body["error"]


async def test_create_pond_rejects_user_id_in_body(
    client_with_demo_user: AsyncClient,
) -> None:
    """安全測試：POST body 帶 user_id → 422（extra='forbid' 攔截）。

    這個防線確保 client 無法偽造 user_id 跨用戶建立資源。
    即使 current_user dep 會覆蓋，也要在 schema 層先拒絕，避免未來
    重構時不小心讓 client-supplied user_id 滲透到 ORM。
    """
    payload = _valid_pond_payload()
    payload["user_id"] = 999
    resp = await client_with_demo_user.post("/api/v1/ponds", json=payload)
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


# ---------------------------------------------------------------------------
# PATCH /ponds/{id}
# ---------------------------------------------------------------------------
async def test_patch_pond_partial_update(client_with_demo_user: AsyncClient) -> None:
    """只傳 name → 其他欄位不變。"""
    create_resp = await client_with_demo_user.post(
        "/api/v1/ponds", json=_valid_pond_payload(name="原名")
    )
    pond_id = create_resp.json()["id"]

    patch_resp = await client_with_demo_user.patch(
        f"/api/v1/ponds/{pond_id}", json={"name": "新名"}
    )
    assert patch_resp.status_code == 200
    body = patch_resp.json()
    assert body["name"] == "新名"
    assert body["species"] == "white_shrimp"  # 沒變
    assert body["volume_m3"] == 100.0


async def test_patch_pond_404_when_missing(client_with_demo_user: AsyncClient) -> None:
    """PATCH 不存在的 id → 404 envelope。"""
    resp = await client_with_demo_user.patch("/api/v1/ponds/9999", json={"name": "x"})
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "POND_NOT_FOUND"


async def test_patch_pond_rejects_stocked_at(
    client_with_demo_user: AsyncClient,
) -> None:
    """schema 不放 stocked_at + extra='forbid' → 修改 stocked_at 應 422。

    放苗日期是歷史事實，不允許修改（會讓後續所有日齡計算錯亂）。
    用 schema 層強制而非 endpoint 內手寫檢查 — schema 即合約。
    """
    create_resp = await client_with_demo_user.post("/api/v1/ponds", json=_valid_pond_payload())
    pond_id = create_resp.json()["id"]

    resp = await client_with_demo_user.patch(
        f"/api/v1/ponds/{pond_id}", json={"stocked_at": "2025-01-01"}
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_patch_pond_allows_species_change(
    client_with_demo_user: AsyncClient,
) -> None:
    """species 在 demo 階段允許修改（README 已註明這是簡化）。"""
    create_resp = await client_with_demo_user.post(
        "/api/v1/ponds", json=_valid_pond_payload(species="white_shrimp")
    )
    pond_id = create_resp.json()["id"]

    resp = await client_with_demo_user.patch(
        f"/api/v1/ponds/{pond_id}", json={"species": "tilapia"}
    )
    assert resp.status_code == 200
    assert resp.json()["species"] == "tilapia"


# ---------------------------------------------------------------------------
# Envelope 格式守護
# ---------------------------------------------------------------------------
async def test_envelope_for_generic_http_exception(
    client_with_demo_user: AsyncClient,
) -> None:
    """T2.5：守護 envelope handler 的 detail-not-dict 分支契約。

    HTTPException 的 detail 可能是 dict (`{"code","message"}`) 或 raw
    string。Envelope handler 的存在意義就是「無論哪種，輸出格式一致」。
    這個測試守護的是這個承諾，而不是 coverage 數字。

    取自 starlette 內建 404（FastAPI 對未匹配路徑的預設 detail="Not Found"
    raw string），這正是非 dict detail 的典型情境。
    """
    # 404 預設走 starlette 內建，detail 是 raw string "Not Found"
    resp = await client_with_demo_user.get("/api/v1/this-route-does-not-exist")
    assert resp.status_code == 404
    body = resp.json()
    # 必為 envelope 格式，不是預設 {"detail": "Not Found"}
    assert "error" in body
    assert "detail" not in body
    assert body["error"]["code"] == "HTTP_404"
    assert body["error"]["message"] == "Not Found"


async def test_validation_error_returns_envelope_format(
    client_with_demo_user: AsyncClient,
) -> None:
    """守門：422 回應必須是 envelope 格式，不是 FastAPI 預設 {"detail":[...]}。

    若有人不小心動了 main.py 的 exception handler 註冊順序，這個測試
    立刻紅。比註解可靠十倍。
    """
    # 故意打不合法 body 觸發 422
    resp = await client_with_demo_user.post("/api/v1/ponds", json={})
    assert resp.status_code == 422
    body = resp.json()
    # ✅ 必須是 envelope
    assert "error" in body
    assert body["error"]["code"] == "VALIDATION_ERROR"
    # ❌ 不該是 FastAPI 預設格式
    assert "detail" not in body, "預設 {'detail': [...]} 漏掉了 envelope"


async def test_404_error_returns_envelope_format(
    client_with_demo_user: AsyncClient,
) -> None:
    """守門：404 也走 envelope（不是預設 {"detail":"Not Found"}）。"""
    resp = await client_with_demo_user.get("/api/v1/ponds/9999")
    assert resp.status_code == 404
    body = resp.json()
    assert "error" in body
    assert body["error"]["code"] == "POND_NOT_FOUND"
    assert "detail" not in body


async def test_503_when_demo_user_not_seeded(
    client_with_db: AsyncClient,
) -> None:
    """get_current_user 找不到 demo user 時應回 503 + 可複製貼上的修復指令。

    用 client_with_db（沒 seed user）而非 client_with_demo_user。
    """
    resp = await client_with_db.get("/api/v1/ponds")
    assert resp.status_code == 503
    body = resp.json()
    assert body["error"]["code"] == "DEMO_USER_NOT_SEEDED"
    # 訊息必須是英文 + 含可複製貼上的指令
    msg = body["error"]["message"]
    assert "uv run python -m app.reset_db" in msg
