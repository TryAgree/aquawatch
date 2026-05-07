"""CLI（main.py）測試。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from simulator.main import _build_parser, _validate_args, cli


def test_cli_disease_profile_raises_notimplemented() -> None:
    """T2.4.5：disease profile 仍 raise NotImplementedError（T4.1 才實作）。"""
    parser = _build_parser()
    args = parser.parse_args(["--pond-id", "1", "--profile", "disease"])
    with pytest.raises(NotImplementedError, match="T4.1"):
        _validate_args(parser, args)


def test_cli_low_oxygen_profile_validates_with_duration() -> None:
    """T2.4.5：low_oxygen + 帶 duration → 通過驗證（不 raise）。"""
    parser = _build_parser()
    args = parser.parse_args(
        ["--pond-id", "1", "--profile", "low_oxygen", "--duration-seconds", "60"]
    )
    # 不 raise
    _validate_args(parser, args)


def test_cli_low_oxygen_requires_duration(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """T2.4.5：low_oxygen 必須帶 --duration-seconds（DO 線性下降需明確終點）。"""
    with pytest.raises(SystemExit):
        cli(["--pond-id", "1", "--profile", "low_oxygen"])
    err = capsys.readouterr().err
    assert "duration-seconds" in err


def test_cli_file_output_requires_path(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--output=file 缺 --output-path 應 SystemExit + 錯誤訊息。"""
    with pytest.raises(SystemExit):
        cli(["--pond-id", "1", "--output", "file"])
    err = capsys.readouterr().err
    assert "--output-path" in err


def test_cli_http_output_requires_url(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--output=http 缺 --http-url 應 SystemExit。"""
    with pytest.raises(SystemExit):
        cli(["--pond-id", "1", "--output", "http"])
    err = capsys.readouterr().err
    assert "--http-url" in err


def test_cli_http_url_must_start_with_scheme(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--http-url 必須以 http:// 或 https:// 開頭。"""
    with pytest.raises(SystemExit):
        cli(
            [
                "--pond-id",
                "1",
                "--output",
                "http",
                "--http-url",
                "localhost:8000",
            ]
        )
    err = capsys.readouterr().err
    assert "http://" in err and "https://" in err


def test_cli_http_url_trailing_slash_stripped() -> None:
    """--http-url 結尾斜線應被砍掉，避免拼接 //api/v1/..."""
    parser = _build_parser()
    args = parser.parse_args(
        [
            "--pond-id",
            "1",
            "--output",
            "http",
            "--http-url",
            "http://localhost:8000/",
        ]
    )
    _validate_args(parser, args)
    assert args.http_url == "http://localhost:8000"


def test_cli_demo_mode_and_interval_mutually_exclusive(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--demo-mode 與 --interval-seconds 同時指定應 SystemExit。"""
    with pytest.raises(SystemExit):
        cli(
            [
                "--pond-id",
                "1",
                "--demo-mode",
                "--interval-seconds",
                "5",
            ]
        )
    err = capsys.readouterr().err
    # argparse 內建錯誤訊息包含 'not allowed with'
    assert "not allowed with" in err.lower() or "argument" in err.lower()


def test_cli_duration_limit_with_stdout(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--duration-seconds 限制應乾淨退出，產出 N 筆 JSON Lines 與 [OK] 訊息。"""
    rc = cli(
        [
            "--pond-id",
            "1",
            "--duration-seconds",
            "0.18",
            "--interval-seconds",
            "0.05",
            "--output",
            "stdout",
        ]
    )
    captured = capsys.readouterr()
    # 主資料在 stdout
    out_lines = [ln for ln in captured.out.splitlines() if ln.strip()]
    assert 3 <= len(out_lines) <= 5, f"expected ~4, got {len(out_lines)}"
    for ln in out_lines:
        parsed = json.loads(ln)
        assert parsed["pond_id"] == 1
        assert parsed["source"] == "simulator"
    # rc 應為產出筆數
    assert rc == len(out_lines)
    # [OK] 在 stderr
    assert "[OK]" in captured.err


def test_cli_duration_limit_with_file(tmp_path: Path) -> None:
    """--output file 寫入指定路徑，內容為 JSON Lines 且為 LF 換行。"""
    out = tmp_path / "test.jsonl"
    cli(
        [
            "--pond-id",
            "5",
            "--duration-seconds",
            "0.18",
            "--interval-seconds",
            "0.05",
            "--output",
            "file",
            "--output-path",
            str(out),
        ]
    )
    raw = out.read_bytes()
    assert b"\r\n" not in raw, "FileSink 不應寫出 CRLF"
    lines = out.read_text(encoding="utf-8").splitlines()
    assert len(lines) >= 3
    for ln in lines:
        assert json.loads(ln)["pond_id"] == 5
