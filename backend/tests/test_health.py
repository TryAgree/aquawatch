"""健康檢查端點測試。參見 ARCHITECTURE.md §6.2。"""

from datetime import datetime

from httpx import AsyncClient


async def test_health_returns_200(client: AsyncClient) -> None:
    """/api/v1/health 應回 200。"""
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200


async def test_health_payload_shape(client: AsyncClient) -> None:
    """回應應包含 status、version、timestamp 三個欄位。"""
    resp = await client.get("/api/v1/health")
    payload = resp.json()
    assert payload["status"] == "ok"
    assert payload["version"] == "0.1.0"
    assert "timestamp" in payload


async def test_health_timestamp_is_iso8601(client: AsyncClient) -> None:
    """timestamp 必須能被 datetime.fromisoformat 解析（架構書 §6.1）。"""
    resp = await client.get("/api/v1/health")
    timestamp = resp.json()["timestamp"]
    # 不應拋例外
    parsed = datetime.fromisoformat(timestamp)
    assert parsed.tzinfo is not None, "timestamp 必須包含時區資訊（UTC）"
