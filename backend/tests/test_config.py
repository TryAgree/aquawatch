"""Settings 測試（T6.4）：守備 CORS list 解析的邊界條件。"""

from __future__ import annotations

from app.config import Settings


def test_cors_allow_origins_default_includes_dev_ports() -> None:
    """預設值含 5173 (Vite) + 3000 (Next.js)，dev 模式無感啟動。"""
    s = Settings()
    origins = s.cors_allow_origins_list
    assert "http://localhost:5173" in origins
    assert "http://localhost:3000" in origins


def test_cors_allow_origins_strips_whitespace() -> None:
    """逗號 + 空白格式的 env var（人類常見輸入）正確解析。"""
    s = Settings(cors_allow_origins=" https://a.com , https://b.com  ")
    assert s.cors_allow_origins_list == ["https://a.com", "https://b.com"]


def test_cors_allow_origins_handles_trailing_comma() -> None:
    """trailing comma / 多餘 separator 不產生空字串 entry。"""
    s = Settings(cors_allow_origins="https://a.com,,https://b.com,")
    assert s.cors_allow_origins_list == ["https://a.com", "https://b.com"]


def test_cors_allow_origins_single_origin() -> None:
    """單一 origin（無逗號）正常解析。"""
    s = Settings(cors_allow_origins="https://aquawatch.vercel.app")
    assert s.cors_allow_origins_list == ["https://aquawatch.vercel.app"]
