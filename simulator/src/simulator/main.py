"""AquaWatch simulator CLI 入口（T1.5）。

用法範例：

    aquawatch-simulator --pond-id 1 --output stdout
    aquawatch-simulator --pond-id 1 --output file --output-path /tmp/out.jsonl
    aquawatch-simulator --pond-id 1 --output http --http-url http://localhost:8000
    aquawatch-simulator --pond-id 1 --duration-seconds 30 --demo-mode

預設 `--interval-seconds 10`：dev 觀察用快速間隔。
真實感測器頻率（每 10 分鐘一筆）請傳 `--interval-seconds 600`。
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from collections.abc import Sequence

from simulator.sinks import FileSink, HttpSink, OutputSink, StdoutSink
from simulator.streaming import generate_streaming_readings


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aquawatch-simulator",
        description="AquaWatch water quality simulator: continuous stream of synthetic readings.",
    )
    parser.add_argument("--pond-id", type=int, required=True, help="Target pond id")

    # interval / demo-mode 互斥（D2=A）
    interval_group = parser.add_mutually_exclusive_group()
    interval_group.add_argument(
        "--interval-seconds",
        type=float,
        default=10.0,
        help="Sampling interval in seconds (default 10; production sensors use 600)",
    )
    interval_group.add_argument(
        "--demo-mode",
        action="store_true",
        help="Sugar for --interval-seconds 10 (the default; included for explicit demo intent)",
    )

    parser.add_argument(
        "--duration-seconds",
        type=float,
        default=None,
        help="Run for N seconds then exit (default: run forever)",
    )
    parser.add_argument(
        "--profile",
        choices=["normal", "low_oxygen", "disease"],
        default="normal",
        help="Water quality profile (only 'normal' implemented in T1.5)",
    )
    parser.add_argument(
        "--species",
        default="white_shrimp",
        help="Species code (white_shrimp / tilapia / grouper / milkfish / sea_bass / other)",
    )
    parser.add_argument(
        "--salinity",
        type=float,
        default=18.0,
        help="Salinity baseline in ppt; pass -1 for freshwater (None)",
    )
    parser.add_argument(
        "--rng-seed",
        type=int,
        default=None,
        help="Deterministic seed (omit for live randomness — recommended for live demo)",
    )
    parser.add_argument(
        "--output",
        choices=["stdout", "file", "http"],
        default="stdout",
        help="Where to send readings",
    )
    parser.add_argument(
        "--output-path",
        default="",
        help="File path (required when --output=file)",
    )
    parser.add_argument(
        "--http-url",
        default="",
        help="Backend base URL (required when --output=http), e.g. http://localhost:8000",
    )
    return parser


def _validate_args(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    """跨欄位驗證（argparse 內建處理單欄位、互斥 group；其餘手寫）。"""
    if args.profile != "normal":
        # 占位：T4.1 才實作
        raise NotImplementedError(
            f"--profile={args.profile} will be implemented in T4.1 "
            "(only 'normal' is supported in T1.5)"
        )
    if args.output == "file" and not args.output_path:
        parser.error("--output=file requires --output-path")
    if args.output == "http":
        if not args.http_url:
            parser.error("--output=http requires --http-url")
        # 強化 4：URL 驗證
        if not (args.http_url.startswith("http://") or args.http_url.startswith("https://")):
            parser.error(f"--http-url must start with http:// or https:// (got {args.http_url!r})")
        # 砍結尾斜線，避免拼接出 //api/v1/...
        args.http_url = args.http_url.rstrip("/")


def _make_sink(args: argparse.Namespace) -> OutputSink:
    if args.output == "stdout":
        return StdoutSink()
    if args.output == "file":
        return FileSink(args.output_path)
    if args.output == "http":
        return HttpSink(args.http_url)
    raise ValueError(f"unknown sink: {args.output}")  # pragma: no cover


async def _run(args: argparse.Namespace) -> int:
    """主迴圈。回傳產出的 reading 筆數。"""
    salinity_baseline: float | None = None if args.salinity == -1 else args.salinity

    sink = _make_sink(args)
    count = 0
    try:
        async with sink:
            try:
                async for payload in generate_streaming_readings(
                    pond_id=args.pond_id,
                    interval_seconds=args.interval_seconds,
                    species=args.species,
                    salinity_baseline=salinity_baseline,
                    duration_seconds=args.duration_seconds,
                    rng_seed=args.rng_seed,
                ):
                    await sink.write(payload)
                    count += 1
            except KeyboardInterrupt:
                print(  # noqa: T201
                    f"[INFO] interrupted, produced {count} readings",
                    file=sys.stderr,
                )
                return count
    finally:
        # async with sink 已處理 aclose；此處保險
        pass
    print(f"[OK] produced {count} readings", file=sys.stderr)  # noqa: T201
    return count


def cli(argv: Sequence[str] | None = None) -> int:
    """同步入口（給 pyproject.toml [project.scripts]）。"""
    parser = _build_parser()
    args = parser.parse_args(argv)
    _validate_args(parser, args)

    try:
        return asyncio.run(_run(args))
    except KeyboardInterrupt:
        # 雙保險：asyncio.run 自身可能在 Windows 收到 KeyboardInterrupt
        print("[INFO] interrupted before any reading produced", file=sys.stderr)  # noqa: T201
        return 0


if __name__ == "__main__":
    raise SystemExit(cli())
