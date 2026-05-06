"""Sinks 測試（Stdout / File / Http）。"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from simulator.sinks import FileSink, HttpSink, StdoutSink, _json_default
from simulator.streaming import ReadingPayload


def _sample_payload(pond_id: int = 1) -> ReadingPayload:
    return ReadingPayload(
        pond_id=pond_id,
        measured_at=datetime(2026, 5, 6, 12, 0, 0, tzinfo=UTC),
        do_mg_l=5.8,
        ph=7.9,
        temp_c=28.4,
        salinity_ppt=None,
    )


# ---------------------------------------------------------------------------
# _json_default
# ---------------------------------------------------------------------------
def test_json_default_aware_datetime() -> None:
    """tzinfo-aware datetime 應序列化為 ISO 8601 字串。"""
    aware = datetime(2026, 5, 6, 12, 0, 0, tzinfo=UTC)
    assert _json_default(aware) == "2026-05-06T12:00:00+00:00"


def test_json_default_naive_datetime_raises() -> None:
    """naive datetime 必須 raise，避免時序資料系統的隱形殺手。"""
    naive = datetime(2026, 5, 6, 12, 0, 0)
    with pytest.raises(ValueError, match="timezone-aware"):
        _json_default(naive)


def test_json_default_unsupported_type_raises() -> None:
    """非 datetime 類型 raise TypeError。"""
    with pytest.raises(TypeError):
        _json_default(object())


# ---------------------------------------------------------------------------
# StdoutSink
# ---------------------------------------------------------------------------
async def test_stdout_sink_writes_jsonl(capsys: pytest.CaptureFixture[str]) -> None:
    """應印出合法 JSON Lines（每行一筆 + 換行結尾）。"""
    sink = StdoutSink()
    async with sink:
        await sink.write(_sample_payload(1))
        await sink.write(_sample_payload(2))

    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    assert len(lines) == 2
    parsed = [json.loads(line) for line in lines]
    assert parsed[0]["pond_id"] == 1
    assert parsed[1]["pond_id"] == 2
    assert parsed[0]["measured_at"] == "2026-05-06T12:00:00+00:00"


# ---------------------------------------------------------------------------
# FileSink
# ---------------------------------------------------------------------------
async def test_file_sink_appends_jsonl(tmp_path: Path) -> None:
    """FileSink 寫入兩筆，內容為兩行合法 JSON。"""
    out = tmp_path / "out.jsonl"
    sink = FileSink(out)
    async with sink:
        await sink.write(_sample_payload(1))
        await sink.write(_sample_payload(2))

    content = out.read_text(encoding="utf-8")
    lines = content.splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["pond_id"] == 1
    assert json.loads(lines[1])["pond_id"] == 2


async def test_file_sink_uses_lf_newline_on_windows(tmp_path: Path) -> None:
    """跨平台一致：必須用 \\n（不可被 Windows text mode 翻成 \\r\\n）。"""
    out = tmp_path / "lf.jsonl"
    sink = FileSink(out)
    async with sink:
        await sink.write(_sample_payload(1))

    raw = out.read_bytes()
    assert b"\r\n" not in raw, "FileSink 不應寫出 CRLF"
    assert raw.endswith(b"\n")


# ---------------------------------------------------------------------------
# HttpSink
# ---------------------------------------------------------------------------
async def test_http_sink_posts_correct_url_and_body() -> None:
    """body 不含 pond_id（已在 URL 路徑中）；URL 為 /api/v1/ponds/{id}/readings。"""
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content)
        return httpx.Response(201)

    sink = HttpSink("http://localhost:8000")
    sink._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    async with sink:
        await sink.write(_sample_payload(7))

    assert captured["url"] == "http://localhost:8000/api/v1/ponds/7/readings"
    assert "pond_id" not in captured["body"]
    assert captured["body"]["measured_at"] == "2026-05-06T12:00:00+00:00"
    assert captured["body"]["source"] == "simulator"


async def test_http_sink_swallows_500_errors(capsys: pytest.CaptureFixture[str]) -> None:
    """server 回 500 時不應 raise；應 log 錯誤後繼續。"""

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500)

    sink = HttpSink("http://localhost:8000")
    sink._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    async with sink:
        # 兩筆都會失敗，但都不該 raise
        await sink.write(_sample_payload(1))
        await sink.write(_sample_payload(2))

    err = capsys.readouterr().err
    assert "[HTTP_ERROR]" in err
    assert "status=500" in err


async def test_http_sink_consecutive_failures_warning(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """連續失敗達 10 次應 stderr 印大字警告（不 raise，繼續跑）。"""

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    sink = HttpSink("http://localhost:8000")
    sink._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    async with sink:
        for i in range(12):
            await sink.write(_sample_payload(i))

    err = capsys.readouterr().err
    assert "WARNING" in err
    assert "consecutive HTTP failures" in err
    # 警告只出現一次
    assert err.count("consecutive HTTP failures") == 1


async def test_http_sink_connection_error_logged() -> None:
    """連線層 exception（非 HTTP status）應 log 為 connection_error。"""

    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    sink = HttpSink("http://localhost:8000")
    sink._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))

    # 攔截 stderr
    import io
    from contextlib import redirect_stderr

    buf = io.StringIO()
    with redirect_stderr(buf):
        async with sink:
            await sink.write(_sample_payload(1))

    err = buf.getvalue()
    assert "[HTTP_ERROR]" in err
    assert "status=connection_error" in err
