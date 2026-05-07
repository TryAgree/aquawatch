"""池子情境（正常 / 缺氧 / 病害）的水質產生函式。

T1.4 範圍只實作「正常」情境，T4.1 補上缺氧與病害變體。

# 物理模型 — 24 小時日週期
DO 日週期：高峰 15:00（藻類光合作用累積峰值，落後正午約 3 小時）
           低點 03:00（夜間呼吸消耗 + 黎明前藻類停止產氧）
水溫日週期：跟著氣溫，高峰 15:00、低點 05:00（水體熱慣性）
pH 日週期：與 DO 連動（CO₂ 消耗推升 pH），同相位
鹽度：依物種定值 ± 微幅雜訊；淡水池為 None
噪音：常態分布、確定性 seed（rng_seed=42 預設），讓 demo 截圖可重現

# 養殖場時區
模擬假設台灣養殖戶（UTC+8）。日週期計算用「當地時間小時」，
但對外回傳的 measured_at 仍為 UTC，與 ARCHITECTURE.md §6.1 一致。
"""

from __future__ import annotations

import math
import random
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

# 養殖場時區。日週期計算用，不影響 measured_at 的 UTC 儲存。
LOCAL_TZ = timezone(timedelta(hours=8))

# 物種偏移表（業界粗略數值，T4.3 病害規則建立後重新校準）。
# DO 偏移：高密度耗氧物種偏負；耐缺氧物種偏正。
# 溫度偏移：偏好涼水物種偏負，熱帶物種偏正。
# TODO(T4.3): 病害規則建立後重新校準
SPECIES_OFFSETS: dict[str, dict[str, float]] = {
    "white_shrimp": {"do": -0.5, "temp": +0.5},  # 高密度耗氧、偏好溫水
    "tilapia": {"do": +0.3, "temp": 0.0},  # 耐缺氧、廣溫
    "grouper": {"do": -0.2, "temp": -1.0},  # 海水魚、偏好涼水
    "milkfish": {"do": 0.0, "temp": +1.0},  # 熱帶魚、耐溫變
    "sea_bass": {"do": -0.3, "temp": -0.5},  # 半海水、中等需氧
    "other": {"do": 0.0, "temp": 0.0},  # 預設
}

# 日週期參數（中心值與振幅）。
_DO_CENTER = 7.5  # mg/L
_DO_AMPLITUDE = 2.5  # ±2.5 → 範圍 5.0~10.0
_TEMP_CENTER = 27.0  # °C
_TEMP_AMPLITUDE = 1.5  # ±1.5 → 範圍 25.5~28.5
_PH_CENTER = 8.0
_PH_AMPLITUDE = 0.25  # ±0.25 → 範圍 7.75~8.25
_DO_PEAK_HOUR = 15  # 高峰小時（local time）
_TEMP_PEAK_HOUR = 15
_PH_PEAK_HOUR = 15  # 與 DO 連動

# 噪音標準差。常態分布 → 大多數樣本落在 ±2σ 內。
_DO_NOISE_SIGMA = 0.15
_TEMP_NOISE_SIGMA = 0.05
_PH_NOISE_SIGMA = 0.02
_SAL_NOISE_SIGMA_RATIO = 0.02

# Low oxygen 情境（T2.4.5 demo 用）
_LOW_OXYGEN_DO_START = 6.0  # 起點 DO（mg/L），接近正常
_LOW_OXYGEN_DO_END = 2.5  # 終點 DO（mg/L），跌破 do_critical 門檻 3.0
_LOW_OXYGEN_DO_NOISE = 0.05  # 讓曲線有顆粒感，避免看起來像理論線
_LOW_OXYGEN_PH_NOISE = 0.05
_LOW_OXYGEN_TEMP_NOISE = 0.2
_LOW_OXYGEN_PH_CENTER = 8.0
_LOW_OXYGEN_TEMP_CENTER = 28.0


@dataclass(frozen=True)
class WaterQualityPoint:
    """純資料容器（不依賴 SQLAlchemy / Pydantic）。"""

    measured_at: datetime  # UTC
    do_mg_l: float
    ph: float
    temp_c: float
    salinity_ppt: float | None


def _diurnal(local_hour: float, center: float, amplitude: float, peak_hour: float) -> float:
    """24 小時 cosine 日週期。peak_hour 處達最大值。"""
    return center + amplitude * math.cos(2 * math.pi * (local_hour - peak_hour) / 24)


def _to_local_hour(t_utc: datetime) -> float:
    """UTC datetime → 當地小時（含分數，e.g. 15.5 = 15:30）。"""
    if t_utc.tzinfo is None:
        raise ValueError("measured_at 必須帶 tzinfo（UTC）")  # pragma: no cover  defensive
    local = t_utc.astimezone(LOCAL_TZ)
    return local.hour + local.minute / 60.0 + local.second / 3600.0


def compute_water_quality(
    t: datetime,
    species: str,
    salinity_baseline: float | None,
    rng: random.Random,
) -> WaterQualityPoint:
    """計算單一時間點的水質讀數（純函式，不維護內部狀態）。

    供 `generate_normal_readings()`（歷史批次）與 `streaming.py`
    （即時串流）共用，避免兩處重複實作日週期物理模型。

    Args:
        t: 量測時間（UTC，必帶 tzinfo）
        species: 物種代碼，需在 SPECIES_OFFSETS 內
        salinity_baseline: 鹽度基準（ppt）；None 代表淡水
        rng: 隨機數生成器（呼叫端控制種子，影響 noise 確定性）

    Raises:
        ValueError: t 缺 tzinfo 或 species 未知
    """
    if t.tzinfo is None:
        raise ValueError("t 必須帶 tzinfo（UTC）")
    if species not in SPECIES_OFFSETS:
        raise ValueError(f"未知物種 {species!r}；合法值：{sorted(SPECIES_OFFSETS.keys())}")

    offsets = SPECIES_OFFSETS[species]
    h = _to_local_hour(t)
    do = (
        _diurnal(h, _DO_CENTER, _DO_AMPLITUDE, _DO_PEAK_HOUR)
        + offsets["do"]
        + rng.gauss(0, _DO_NOISE_SIGMA)
    )
    temp = (
        _diurnal(h, _TEMP_CENTER, _TEMP_AMPLITUDE, _TEMP_PEAK_HOUR)
        + offsets["temp"]
        + rng.gauss(0, _TEMP_NOISE_SIGMA)
    )
    ph = _diurnal(h, _PH_CENTER, _PH_AMPLITUDE, _PH_PEAK_HOUR) + rng.gauss(0, _PH_NOISE_SIGMA)
    if salinity_baseline is None:
        sal: float | None = None
    else:
        sal = salinity_baseline + rng.gauss(0, salinity_baseline * _SAL_NOISE_SIGMA_RATIO)

    return WaterQualityPoint(
        measured_at=t,
        do_mg_l=round(do, 2),
        ph=round(ph, 2),
        temp_c=round(temp, 2),
        salinity_ppt=round(sal, 2) if sal is not None else None,
    )


def generate_normal_readings(
    start: datetime,
    end: datetime,
    interval_minutes: int = 10,
    species: str = "white_shrimp",
    salinity_baseline: float | None = 18.0,
    rng_seed: int = 42,
) -> Iterator[WaterQualityPoint]:
    """產生 [start, end) 期間、每 interval_minutes 一筆的「正常」水質讀數。

    歷史批次模式：用於 seed_db。即時串流請改用 streaming.py。

    Args:
        start: 起始時間（UTC，必帶 tzinfo）
        end: 結束時間（UTC，必帶 tzinfo），不含
        interval_minutes: 取樣間隔（分鐘），預設 10
        species: 物種代碼，影響 DO / 溫度中心偏移
        salinity_baseline: 鹽度基準（ppt）；None 代表淡水池
        rng_seed: 確定性隨機種子，預設 42（截圖可重現）

    Yields:
        WaterQualityPoint，依時序

    Raises:
        ValueError: start / end 缺 tzinfo，或 species 不在 SPECIES_OFFSETS
    """
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("start / end 必須帶 tzinfo")  # pragma: no cover  defensive

    rng = random.Random(rng_seed)
    step = timedelta(minutes=interval_minutes)
    t = start
    while t < end:
        yield compute_water_quality(t, species, salinity_baseline, rng)
        t += step


def generate_low_oxygen_readings(
    start: datetime,
    end: datetime,
    interval_seconds: int = 10,
    species: str = "white_shrimp",
    salinity_baseline: float | None = 18.0,
    rng_seed: int | None = 42,
) -> Iterator[WaterQualityPoint]:
    """缺氧情境：DO 從 6.0 線性下降至 2.5（跨 [start, end) 期間）。

    pH 維持 8.0、溫度維持 28°C，僅 DO 下降。模擬真實場景：
    凌晨藻類停止產氧 + 蝦群高密度耗氧 → DO 持續下降至危險區間。
    用於 T2.4.5 demo 拍片展示 do_warning / do_critical 警報觸發流程。

    Args:
        start: 起始時間（UTC，必帶 tzinfo）
        end: 結束時間（UTC，必帶 tzinfo），不含。對應 DO 達 2.5 的時刻
        interval_seconds: 取樣間隔（秒），預設 10
        species: 物種代碼（保留供未來物種特定 DO 響應差異）
        salinity_baseline: 鹽度基準（ppt）；None 為淡水
        rng_seed: 確定性種子；None = 真隨機

    Yields:
        WaterQualityPoint，依時序

    Raises:
        ValueError: start / end 缺 tzinfo，或 species 不在 SPECIES_OFFSETS
    """
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("start / end 必須帶 tzinfo")
    if species not in SPECIES_OFFSETS:
        raise ValueError(  # pragma: no cover  defensive
            f"未知物種 {species!r}；合法值：{sorted(SPECIES_OFFSETS.keys())}"
        )

    rng = random.Random(rng_seed) if rng_seed is not None else random.Random()
    total_seconds = (end - start).total_seconds()
    if total_seconds <= 0:
        return  # pragma: no cover  defensive: end <= start 是呼叫端錯誤

    step = timedelta(seconds=interval_seconds)
    t = start
    while t < end:
        # DO 線性下降進度（0 → 1）
        progress = min((t - start).total_seconds() / total_seconds, 1.0)
        do_base = _LOW_OXYGEN_DO_START + progress * (_LOW_OXYGEN_DO_END - _LOW_OXYGEN_DO_START)
        do = do_base + rng.gauss(0, _LOW_OXYGEN_DO_NOISE)

        ph = _LOW_OXYGEN_PH_CENTER + rng.gauss(0, _LOW_OXYGEN_PH_NOISE)
        temp = _LOW_OXYGEN_TEMP_CENTER + rng.gauss(0, _LOW_OXYGEN_TEMP_NOISE)

        if salinity_baseline is None:  # pragma: no cover  low_oxygen 淡水變體尚無 demo 場景
            sal: float | None = None
        else:
            sal = salinity_baseline + rng.gauss(0, salinity_baseline * _SAL_NOISE_SIGMA_RATIO)

        yield WaterQualityPoint(
            measured_at=t,
            do_mg_l=round(do, 2),
            ph=round(ph, 2),
            temp_c=round(temp, 2),
            salinity_ppt=round(sal, 2) if sal is not None else None,
        )
        t += step
