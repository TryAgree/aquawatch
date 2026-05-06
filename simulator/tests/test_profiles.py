"""compute_water_quality 純函式測試。"""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta

import pytest

from simulator.profiles import LOCAL_TZ, SPECIES_OFFSETS, compute_water_quality


def _local_to_utc(year: int, month: int, day: int, hour: int) -> datetime:
    """指定 local 小時建立對應的 UTC datetime。"""
    return datetime(year, month, day, hour, tzinfo=LOCAL_TZ).astimezone(UTC)


def test_compute_water_quality_diurnal_high() -> None:
    """local 15:00 應接近 DO 高峰（中心 + amplitude）。

    白蝦 DO 中心 7.5 - 0.5（物種偏移） + 2.5（峰值）= 9.5 mg/L 附近。
    噪音 σ=0.15，4σ = 0.6 內應全部覆蓋。
    """
    t = _local_to_utc(2026, 5, 6, 15)
    rng = random.Random(42)
    point = compute_water_quality(t, "white_shrimp", 18.0, rng)
    assert 9.0 <= point.do_mg_l <= 10.0


def test_compute_water_quality_diurnal_low() -> None:
    """local 03:00 應接近 DO 低點（中心 - amplitude）。"""
    t = _local_to_utc(2026, 5, 6, 3)
    rng = random.Random(42)
    point = compute_water_quality(t, "white_shrimp", 18.0, rng)
    # 中心 7.5 - 0.5 - 2.5 = 4.5 mg/L
    assert 4.0 <= point.do_mg_l <= 5.0


def test_compute_water_quality_unknown_species_raises() -> None:
    """未列入 SPECIES_OFFSETS 的物種應 raise。"""
    rng = random.Random(0)
    with pytest.raises(ValueError, match="未知物種"):
        compute_water_quality(datetime.now(UTC), "narwhal", 18.0, rng)


def test_compute_water_quality_naive_datetime_raises() -> None:
    """缺 tzinfo 的 datetime 應 raise（隱形殺手防線）。"""
    rng = random.Random(0)
    naive = datetime(2026, 5, 6, 15)  # 無 tzinfo
    with pytest.raises(ValueError, match="tzinfo"):
        compute_water_quality(naive, "white_shrimp", 18.0, rng)


def test_compute_water_quality_freshwater_returns_none_salinity() -> None:
    """salinity_baseline=None 應回傳 None。"""
    t = _local_to_utc(2026, 5, 6, 12)
    point = compute_water_quality(t, "tilapia", None, random.Random(0))
    assert point.salinity_ppt is None


def test_species_offsets_completeness() -> None:
    """6 個物種列舉值都在 SPECIES_OFFSETS 內。"""
    expected = {"white_shrimp", "tilapia", "grouper", "milkfish", "sea_bass", "other"}
    assert set(SPECIES_OFFSETS.keys()) == expected


def test_water_quality_values_rounded() -> None:
    """數值應已四捨五入到 2 位小數。"""
    t = _local_to_utc(2026, 5, 6, 12) + timedelta(minutes=37)
    point = compute_water_quality(t, "white_shrimp", 18.0, random.Random(42))
    for val in (point.do_mg_l, point.ph, point.temp_c, point.salinity_ppt):
        if val is None:
            continue
        # round(x, 2) 結果的小數位數最多 2 位
        assert abs(val * 100 - round(val * 100)) < 1e-9
