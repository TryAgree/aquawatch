"""compute_water_quality 純函式測試。"""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta

import pytest

from simulator.profiles import (
    LOCAL_TZ,
    SPECIES_OFFSETS,
    compute_water_quality,
    generate_low_oxygen_readings,
)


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


# ---------------------------------------------------------------------------
# generate_low_oxygen_readings (T2.4.5)
# ---------------------------------------------------------------------------
def test_low_oxygen_starts_near_6_mg_l() -> None:
    """缺氧情境第一筆 DO 應接近 6.0（起點）。"""
    from datetime import UTC

    start = datetime(2026, 5, 7, 12, 0, 0, tzinfo=UTC)
    end = start + timedelta(seconds=60)
    points = list(generate_low_oxygen_readings(start, end, interval_seconds=5))
    assert len(points) > 0
    # 起點 DO ~6.0，noise σ=0.05 → ±0.2 內可接受
    assert 5.7 <= points[0].do_mg_l <= 6.3, f"first DO {points[0].do_mg_l} not near 6.0"


def test_low_oxygen_ends_near_2_5_mg_l() -> None:
    """缺氧情境倒數第一筆 DO 應接近 2.5（終點，跌破 critical 門檻）。"""
    from datetime import UTC

    start = datetime(2026, 5, 7, 12, 0, 0, tzinfo=UTC)
    end = start + timedelta(seconds=60)
    points = list(generate_low_oxygen_readings(start, end, interval_seconds=5))
    last_do = points[-1].do_mg_l
    # 終點 progress ≈ (60-5)/60 ≈ 0.917 → DO ≈ 6 - 0.917*3.5 ≈ 2.79
    assert 2.5 <= last_do <= 3.1, f"last DO {last_do} not near end-of-curve"


def test_low_oxygen_ph_temp_remain_normal() -> None:
    """缺氧情境只變 DO；pH/temp 維持 8.0/28.0 ± noise。"""
    from datetime import UTC

    start = datetime(2026, 5, 7, 12, 0, 0, tzinfo=UTC)
    end = start + timedelta(seconds=120)
    points = list(generate_low_oxygen_readings(start, end, interval_seconds=10))
    for p in points:
        assert 7.7 <= p.ph <= 8.3, f"pH {p.ph} drifted outside ±0.3 of 8.0"
        assert 27.0 <= p.temp_c <= 29.0, f"temp {p.temp_c} drifted outside ±1.0 of 28"


def test_low_oxygen_naive_datetime_raises() -> None:
    """守備：naive datetime 必須 raise（與 normal profile 一致）。"""
    naive = datetime(2026, 5, 7, 12, 0, 0)
    with pytest.raises(ValueError, match="tzinfo"):
        list(generate_low_oxygen_readings(naive, naive + timedelta(seconds=60)))


def test_low_oxygen_monotonically_decreasing_trend() -> None:
    """整體趨勢應遞減：取首尾平均，後段 DO 應顯著低於前段。

    用區間平均避免單點 noise（與 T1.4 diurnal 測試同手法）。
    """
    from datetime import UTC

    start = datetime(2026, 5, 7, 12, 0, 0, tzinfo=UTC)
    end = start + timedelta(seconds=120)
    points = list(generate_low_oxygen_readings(start, end, interval_seconds=5))
    n = len(points)
    first_quarter = points[: n // 4]
    last_quarter = points[3 * n // 4 :]
    first_mean = sum(p.do_mg_l for p in first_quarter) / len(first_quarter)
    last_mean = sum(p.do_mg_l for p in last_quarter) / len(last_quarter)
    assert last_mean < first_mean - 1.5, (
        f"DO 未顯著下降：first_mean={first_mean:.2f}, last_mean={last_mean:.2f}"
    )
