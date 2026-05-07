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
from datetime import UTC, datetime, timedelta

from simulator.profiles import generate_low_oxygen_readings
from simulator.sinks import FileSink, HttpSink, OutputSink, StdoutSink
from simulator.streaming import ReadingPayload, generate_streaming_readings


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
    if args.profile == "disease":
        # T4.1 才實作；low_oxygen 已於 T2.4.5 實作
        raise NotImplementedError(
            "--profile=disease will be implemented in T4.1 (supported profiles: normal, low_oxygen)"
        )
    if args.profile == "low_oxygen" and args.duration_seconds is None:
        parser.error(
            "--profile=low_oxygen requires --duration-seconds "
            "(DO 從 6.0 線性降至 2.5 需要明確終點時長)"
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
    # HttpSink 本身已由 test_sinks.py 完整覆蓋；此 dispatch 純 boilerplate。
    if args.output == "http":  # pragma: no cover
        return HttpSink(args.http_url)
    raise ValueError(f"unknown sink: {args.output}")  # pragma: no cover


async def _run_low_oxygen(
    args: argparse.Namespace, sink: OutputSink, salinity_baseline: float | None
) -> int:
    """缺氧 demo 情境：用 batch generator + 按真實時鐘 yield。

    profiles.generate_low_oxygen_readings 為 sync iterator，這裡按
    measured_at 與真實時鐘的差距 sleep，達成「即時感」demo 效果。
    """
    duration = args.duration_seconds  # _validate_args 已守備非 None
    start = datetime.now(UTC)
    end = start + timedelta(seconds=duration)
    count = 0
    for wq in generate_low_oxygen_readings(
        start=start,
        end=end,
        interval_seconds=int(args.interval_seconds),
        species=args.species,
        salinity_baseline=salinity_baseline,
        rng_seed=args.rng_seed,
    ):
        # 按時鐘等到 measured_at（漂移修正同 streaming.py 風格）
        delta = (wq.measured_at - datetime.now(UTC)).total_seconds()
        if delta > 0:
            await asyncio.sleep(delta)
        payload = ReadingPayload(
            pond_id=args.pond_id,
            measured_at=wq.measured_at,
            do_mg_l=wq.do_mg_l,
            ph=wq.ph,
            temp_c=wq.temp_c,
            salinity_ppt=wq.salinity_ppt,
        )
        await sink.write(payload)
        count += 1
    return count


async def _run(args: argparse.Namespace) -> int:
    """主迴圈。回傳產出的 reading 筆數。依 profile dispatch。"""
    salinity_baseline: float | None = None if args.salinity == -1 else args.salinity

    sink = _make_sink(args)
    count = 0
    async with sink:
        try:
            if args.profile == "low_oxygen":
                count = await _run_low_oxygen(args, sink, salinity_baseline)
            else:  # normal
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
        except KeyboardInterrupt:  # pragma: no cover  互動中斷難以在 in-process 測試精確觸發
            print(  # noqa: T201
                f"[INFO] interrupted, produced {count} readings",
                file=sys.stderr,
            )
            return count
    print(f"[OK] produced {count} readings", file=sys.stderr)  # noqa: T201
    return count


def cli(argv: Sequence[str] | None = None) -> int:
    """同步入口（給 pyproject.toml [project.scripts]）。"""
    parser = _build_parser()
    args = parser.parse_args(argv)
    _validate_args(parser, args)

    try:
        return asyncio.run(_run(args))
    except KeyboardInterrupt:  # pragma: no cover  雙保險，互動中斷
        # 雙保險：asyncio.run 自身可能在 Windows 收到 KeyboardInterrupt
        print("[INFO] interrupted before any reading produced", file=sys.stderr)  # noqa: T201
        return 0


if __name__ == "__main__":
    raise SystemExit(cli())
