"""即時串流模式：每 interval_seconds 產一筆 reading（真實時鐘）。

對比 profiles.py 的 generate_normal_readings()（歷史批次、用模擬時間），
本模組是按「真實時鐘」推進的 async generator，供 simulator CLI 用。

# 時鐘漂移修正
不用 `await asyncio.sleep(interval)` 累積誤差，而是用絕對時間錨點：

    next_tick = start + n * interval
    sleep((next_tick - now).total_seconds())

長時間跑也不會偏移。
"""

from __future__ import annotations

import asyncio
import random
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from simulator.profiles import compute_water_quality


@dataclass(frozen=True)
class ReadingPayload:
    """串流模式對外送出的一筆 reading。

    與 WaterQualityPoint 差別：多了 pond_id（CLI 必填參數）。
    """

    pond_id: int
    measured_at: datetime  # UTC
    do_mg_l: float
    ph: float
    temp_c: float
    salinity_ppt: float | None
    source: str = "simulator"

    def to_dict(self) -> dict:
        return {
            "pond_id": self.pond_id,
            "measured_at": self.measured_at,  # 由 _json_default 序列化
            "do_mg_l": self.do_mg_l,
            "ph": self.ph,
            "temp_c": self.temp_c,
            "salinity_ppt": self.salinity_ppt,
            "source": self.source,
        }


async def generate_streaming_readings(
    pond_id: int,
    interval_seconds: float,
    species: str = "white_shrimp",
    salinity_baseline: float | None = 18.0,
    duration_seconds: float | None = None,
    rng_seed: int | None = None,
) -> AsyncIterator[ReadingPayload]:
    """每 interval_seconds 產一筆 ReadingPayload，可選 duration 限制。

    Args:
        pond_id: 池子 id
        interval_seconds: 取樣間隔（秒），可為 float 方便測試
        species: 物種代碼
        salinity_baseline: 鹽度基準；None=淡水
        duration_seconds: 限制總執行時長；None=無限
        rng_seed: 隨機種子；None=真隨機（live demo 預設）

    Raises:
        ValueError: interval_seconds <= 0
    """
    if interval_seconds <= 0:
        raise ValueError(f"interval_seconds 必須 > 0，得到 {interval_seconds}")

    rng = random.Random(rng_seed) if rng_seed is not None else random.Random()
    start = datetime.now(UTC)
    n = 0
    while True:
        next_tick = start + timedelta(seconds=n * interval_seconds)
        # duration 守門
        if duration_seconds is not None:  # pragma: no branch  測試一律帶 duration（無限模式無法測）
            elapsed = (next_tick - start).total_seconds()
            if elapsed >= duration_seconds:
                return

        # 漂移修正：sleep 到 next_tick；若過了就立即發
        delta = (next_tick - datetime.now(UTC)).total_seconds()
        if delta > 0:
            await asyncio.sleep(delta)

        wq = compute_water_quality(next_tick, species, salinity_baseline, rng)
        yield ReadingPayload(
            pond_id=pond_id,
            measured_at=wq.measured_at,
            do_mg_l=wq.do_mg_l,
            ph=wq.ph,
            temp_c=wq.temp_c,
            salinity_ppt=wq.salinity_ppt,
        )
        n += 1
