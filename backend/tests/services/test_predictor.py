"""DO 預測 / 趨勢 / 狀態等級的純函式測試。"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.services import (
    compute_do_trend,
    compute_status_level,
    predict_do_30min,
)


def _t(minutes_ago: float) -> datetime:
    """Helper：產生「相對 base 時間」往前 N 分鐘的 UTC datetime。"""
    base = datetime(2026, 5, 7, 12, 0, 0, tzinfo=UTC)
    return base - timedelta(minutes=minutes_ago)


# ---------------------------------------------------------------------------
# predict_do_30min
# ---------------------------------------------------------------------------
def test_predict_do_30min_perfect_linear() -> None:
    """完美線性序列：DO 每分鐘 +0.1，30 min 後預期 +3.0。

    手算：t=0 DO=5.0、t=10min DO=6.0、t=20min DO=7.0
    最後 measured_at = t=20，外推 30min 後 t=50min → DO = 5 + 0.1*50 = 10.0
    """
    readings = [
        (_t(20), 5.0),
        (_t(10), 6.0),
        (_t(0), 7.0),
    ]
    result = predict_do_30min(readings)
    assert result == 10.0


def test_predict_do_30min_returns_none_below_2_points() -> None:
    """0 / 1 筆都應回 None。"""
    assert predict_do_30min([]) is None
    assert predict_do_30min([(_t(0), 5.0)]) is None


def test_predict_do_30min_returns_none_when_all_same_time() -> None:
    """var(x)=0：所有 measured_at 相同，無法回歸。"""
    same_t = _t(0)
    readings = [(same_t, 5.0), (same_t, 6.0), (same_t, 7.0)]
    assert predict_do_30min(readings) is None


def test_predict_do_30min_flat_line() -> None:
    """完美水平線（var(y)=0 但 var(x)>0）：應回該值，不可 None 或 ZeroDivisionError。

    實際養殖場水質穩定是常態。此案例失敗會讓 UI 顯示「無預測」誤導使用者。
    """
    readings = [
        (_t(20), 5.0),
        (_t(10), 5.0),
        (_t(0), 5.0),
    ]
    result = predict_do_30min(readings)
    assert result == 5.0, f"flat line should predict the same value, got {result}"


def test_predict_do_30min_extrapolates_30min_ahead_of_last_measured_at() -> None:
    """守時間錨點：以「最後一筆 measured_at + 30min」為預測時刻，
    不依賴 server now。"""
    # 兩筆相隔 10min，DO 上升 0.5
    readings = [(_t(10), 5.0), (_t(0), 5.5)]
    result = predict_do_30min(readings)
    # slope = 0.5 / 600s = 0.000833 mg/L/s
    # 從 last 推 30min = 1800s → 增 1.5 → 7.0
    assert result == 7.0


def test_predict_do_30min_falling_trend() -> None:
    """下降序列也應正確處理。"""
    readings = [(_t(20), 8.0), (_t(10), 7.0), (_t(0), 6.0)]
    # 每分鐘 -0.1，從 t=0 推 30min → 6 - 3 = 3.0
    assert predict_do_30min(readings) == 3.0


# ---------------------------------------------------------------------------
# compute_do_trend
# ---------------------------------------------------------------------------
def test_compute_do_trend_rising() -> None:
    """過去 30 分鐘平均 5.0，最後一筆 5.5，差 +0.5 > 0.3 → rising。"""
    readings = [
        (_t(25), 5.0),
        (_t(15), 5.0),
        (_t(5), 5.0),
        (_t(0), 5.5),
    ]
    assert compute_do_trend(readings) == "rising"


def test_compute_do_trend_falling() -> None:
    """過去 30 分鐘平均 6.0，最後一筆 5.5，差 -0.5 → falling。"""
    readings = [
        (_t(25), 6.0),
        (_t(15), 6.0),
        (_t(5), 6.0),
        (_t(0), 5.5),
    ]
    assert compute_do_trend(readings) == "falling"


def test_compute_do_trend_stable_within_threshold() -> None:
    """差距 0.2（< 0.3 閾值）→ stable。"""
    readings = [
        (_t(25), 5.0),
        (_t(15), 5.0),
        (_t(5), 5.0),
        (_t(0), 5.2),
    ]
    assert compute_do_trend(readings) == "stable"


def test_compute_do_trend_returns_none_below_2_points() -> None:
    assert compute_do_trend([]) is None
    assert compute_do_trend([(_t(0), 5.0)]) is None


def test_compute_do_trend_returns_none_when_no_history_in_window() -> None:
    """過去 30min cutoff 內（不含最後一筆）無樣本 → None。

    例：兩筆相隔 1 小時，cutoff=last-30min 取不到第一筆。
    """
    readings = [(_t(60), 5.0), (_t(0), 5.5)]
    assert compute_do_trend(readings) is None


# ---------------------------------------------------------------------------
# compute_status_level
# ---------------------------------------------------------------------------
def test_compute_status_level_thresholds() -> None:
    """三段門檻：< 3.0 critical / < 4.0 warning / 其餘 normal。"""
    assert compute_status_level(2.5) == "critical"
    assert compute_status_level(2.99) == "critical"
    assert compute_status_level(3.0) == "warning"
    assert compute_status_level(3.5) == "warning"
    assert compute_status_level(4.0) == "normal"
    assert compute_status_level(5.0) == "normal"
    assert compute_status_level(10.0) == "normal"


def test_compute_status_level_none_returns_none() -> None:
    """純函式自我守備：None 輸入 → None 輸出，不 raise。"""
    assert compute_status_level(None) is None
