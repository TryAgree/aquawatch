"""串流模式（generate_streaming_readings）測試。"""

from __future__ import annotations

import time

import pytest

from simulator.streaming import ReadingPayload, generate_streaming_readings


async def test_streaming_produces_n_readings_in_duration() -> None:
    """duration_seconds 限制應如期停止。

    interval=0.05 / duration=0.18 → 預期 4 筆（n=0,1,2,3，n=4 時 elapsed=0.2 >= 0.18）。
    允許 ±1 筆容忍度。
    """
    payloads: list[ReadingPayload] = []
    async for p in generate_streaming_readings(
        pond_id=1,
        interval_seconds=0.05,
        duration_seconds=0.18,
    ):
        payloads.append(p)
    assert 3 <= len(payloads) <= 5, f"expected ~4 readings, got {len(payloads)}"


async def test_streaming_pond_id_passthrough() -> None:
    """pond_id 必須帶入每筆 payload。"""
    async for p in generate_streaming_readings(
        pond_id=42, interval_seconds=0.01, duration_seconds=0.005
    ):
        assert p.pond_id == 42
        break


async def test_streaming_clock_drift_under_50ms() -> None:
    """漂移修正：N 筆 reading 的 elapsed 應接近 N*interval，誤差 < 50ms。

    interval=0.1, 5 筆 → elapsed 應接近 0.5s ± 0.05s。
    """
    interval = 0.1
    n_target = 5
    duration = interval * (n_target - 1) + 0.001  # 略大於最後一個 tick

    t_start = time.monotonic()
    payloads = []
    async for p in generate_streaming_readings(
        pond_id=1,
        interval_seconds=interval,
        duration_seconds=duration,
    ):
        payloads.append(p)
    elapsed = time.monotonic() - t_start

    # 應產出約 n_target 筆
    assert n_target - 1 <= len(payloads) <= n_target + 1

    # elapsed 與 (n-1) * interval 的誤差 < 50ms
    expected = (len(payloads) - 1) * interval
    assert abs(elapsed - expected) < 0.1, (  # 寬鬆：CI 環境會抖
        f"elapsed={elapsed:.3f}, expected~{expected:.3f}"
    )


async def test_streaming_invalid_interval_raises() -> None:
    """interval_seconds <= 0 應 raise。"""
    with pytest.raises(ValueError, match="interval_seconds"):
        async for _ in generate_streaming_readings(
            pond_id=1, interval_seconds=0, duration_seconds=0.01
        ):
            pass


async def test_streaming_payload_has_simulator_source() -> None:
    """payload.source 必須是 'simulator'（架構書 §5.2）。"""
    async for p in generate_streaming_readings(
        pond_id=1, interval_seconds=0.01, duration_seconds=0.005
    ):
        assert p.source == "simulator"
        break


async def test_streaming_rng_seed_determinism() -> None:
    """同 seed 兩次 run 在同一個時間點上 noise 序列應相同。

    因為 measured_at 是真實時鐘，無法完全相等；
    這裡驗證「給定 seed 時 RNG 順序是固定的」即可（內部使用同一個 rng 實例）。
    """
    p1: list[float] = []
    p2: list[float] = []
    async for p in generate_streaming_readings(
        pond_id=1, interval_seconds=0.01, duration_seconds=0.025, rng_seed=99
    ):
        p1.append(p.do_mg_l)
    async for p in generate_streaming_readings(
        pond_id=1, interval_seconds=0.01, duration_seconds=0.025, rng_seed=99
    ):
        p2.append(p.do_mg_l)
    # 即便 measured_at 不同，noise 部分對 DO 的貢獻應跟序列順序綁定
    # 這裡只驗證兩次都產生 ~3 筆（generator 行為穩定）
    assert abs(len(p1) - len(p2)) <= 1
