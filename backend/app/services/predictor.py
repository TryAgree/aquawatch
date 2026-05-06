"""DO 預測 / 趨勢 / 狀態判定（純函式 service 層）。

# 設計原則
- 全部純函式，不依賴 ORM / DB / 任何 Pydantic 物件
- 輸入：list[tuple[datetime, float]]（measured_at + DO），呼叫端負責提取
- 不依賴 server 時鐘：cutoff 一律以「最後一筆 measured_at」為錨點
  避免 sensor / server 時鐘漂移造成的 silent bug

# 演算法
- predict_do_30min: least squares 線性回歸 + 外推 30 分鐘
- compute_do_trend: 最後一筆 vs 過去 30 分鐘平均，差距 > 0.3 分標 rising/falling
- compute_status_level: DO 門檻硬編碼（架構書 §7.1）
  TODO(T2.4): 改用 alerts table 的最高等級

參見 ARCHITECTURE.md §8.3。
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Literal

# 趨勢判定閾值：最後一筆 vs 過去 30 分鐘平均的差距（mg/L）
_DO_TREND_THRESHOLD_MG_L = 0.3

# 過去多久算「歷史平均」/ 預測外推時長
_TREND_WINDOW = timedelta(minutes=30)
_PREDICTION_HORIZON_SECONDS = 30 * 60

# DO 門檻（mg/L），架構書 §7.1
_DO_CRITICAL_THRESHOLD = 3.0
_DO_WARNING_THRESHOLD = 4.0

# (measured_at, do_mg_l) tuple；用 stdlib tuple 而非 dataclass（D5=A）
ReadingPoint = tuple[datetime, float]

StatusLevel = Literal["normal", "warning", "critical"]
DoTrend = Literal["rising", "falling", "stable"]


def predict_do_30min(readings: Sequence[ReadingPoint]) -> float | None:
    """以 least squares 線性回歸預測「最後一筆時間 + 30 分鐘」的 DO 值。

    Args:
        readings: (measured_at, do_mg_l) 序列，需 ≥ 2 筆且時間升序

    Returns:
        預測 DO（四捨五入 2 位小數）；< 2 筆或所有 measured_at 相同（var(x)=0）
        時回 None。注意「DO 平直序列」(var(y)=0) 仍會正確回傳該值（slope=0）。
    """
    if len(readings) < 2:
        return None

    # 將時間正規化為相對 epoch seconds（避免大數值精度問題）
    t0 = readings[0][0]
    xs = [(r[0] - t0).total_seconds() for r in readings]
    ys = [r[1] for r in readings]

    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n

    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True))
    var_x = sum((x - mean_x) ** 2 for x in xs)

    if var_x == 0:
        # 所有時間點相同，無法回歸
        return None

    slope = cov / var_x  # mg/L per second
    intercept = mean_y - slope * mean_x

    # 外推到「最後一筆 measured_at + 30 分鐘」
    target_x = (readings[-1][0] - t0).total_seconds() + _PREDICTION_HORIZON_SECONDS
    predicted = slope * target_x + intercept
    return round(predicted, 2)


def compute_do_trend(readings: Sequence[ReadingPoint]) -> DoTrend | None:
    """最後一筆 vs 過去 30 分鐘平均，判定上升 / 下降 / 持平。

    Args:
        readings: (measured_at, do_mg_l) 序列，需 ≥ 2 筆且時間升序

    Returns:
        'rising' / 'falling' / 'stable'；資料不足或過去 30 分鐘內無歷史
        樣本（不含最後一筆）時回 None。

    cutoff 以最後一筆 measured_at 為錨點，不依賴 server now（避免時鐘漂移
    造成的 silent bug）。
    """
    if len(readings) < 2:
        return None

    last_time, current = readings[-1]
    cutoff = last_time - _TREND_WINDOW

    historical = [r[1] for r in readings[:-1] if r[0] >= cutoff]
    if not historical:
        return None

    historical_mean = sum(historical) / len(historical)
    diff = current - historical_mean

    if diff > _DO_TREND_THRESHOLD_MG_L:
        return "rising"
    if diff < -_DO_TREND_THRESHOLD_MG_L:
        return "falling"
    return "stable"


def compute_status_level(do_mg_l: float | None) -> StatusLevel | None:
    """依 DO 門檻判定狀態等級。

    Args:
        do_mg_l: 當前 DO 濃度；None 代表無讀數

    Returns:
        'critical' (DO < 3.0) / 'warning' (3.0 ≤ DO < 4.0) / 'normal' (≥ 4.0)；
        do_mg_l 為 None 時回 None（純函式自我守備，不依賴呼叫端紀律）。

    TODO(T2.4): 整合警報引擎後改用 alerts table 的最高等級（取代 DO-only 規則）
    """
    if do_mg_l is None:
        return None
    if do_mg_l < _DO_CRITICAL_THRESHOLD:
        return "critical"
    if do_mg_l < _DO_WARNING_THRESHOLD:
        return "warning"
    return "normal"
