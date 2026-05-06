"""警報引擎純函式測試（T2.4）。"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.models.alert import AlertCategory, AlertLevel
from app.services import (
    AlertCandidate,
    ReadingSnapshot,
    evaluate_reading,
)


def _t(minutes_ago: float) -> datetime:
    base = datetime(2026, 5, 7, 12, 0, 0, tzinfo=UTC)
    return base - timedelta(minutes=minutes_ago)


def _normal(
    do: float = 7.0, ph: float = 7.9, temp: float = 28.0, age_min: float = 0
) -> ReadingSnapshot:
    return ReadingSnapshot(
        measured_at=_t(age_min),
        do_mg_l=do,
        ph=ph,
        temp_c=temp,
        salinity_ppt=18.0,
    )


def _categories(alerts: list[AlertCandidate]) -> set[AlertCategory]:
    return {a.category for a in alerts}


# ---------------------------------------------------------------------------
# do_critical
# ---------------------------------------------------------------------------
def test_do_critical_triggered_when_below_3() -> None:
    """DO=2.5 → critical alert（瞬時，無需歷史）。"""
    reading = _normal(do=2.5)
    result = evaluate_reading(reading, [reading], suppressed_categories=set())
    assert any(a.category == AlertCategory.DO_CRITICAL for a in result)
    do_critical = next(a for a in result if a.category == AlertCategory.DO_CRITICAL)
    assert do_critical.level == AlertLevel.CRITICAL
    assert "2.5" in do_critical.message
    assert "mg/L" in do_critical.message


def test_do_critical_bypasses_suppression() -> None:
    """蝦命關天：critical 穿透去抖動。

    架構書 §1 痛點 #1 是凌晨缺氧暴斃，30 min 去抖動限制 critical 等於
    警報系統「偽裝在保護」實際沒在保護。當蝦命關天，去抖動讓步。
    """
    reading = _normal(do=2.5)
    suppressed = {AlertCategory.DO_CRITICAL}
    result = evaluate_reading(reading, [reading], suppressed_categories=suppressed)
    # critical 必觸發，不被 suppressed_categories 擋
    assert any(a.category == AlertCategory.DO_CRITICAL for a in result)


def test_normal_reading_no_alerts() -> None:
    """完全正常的 reading：DO=7.0 / ph=7.9 / temp=28，無警報。"""
    reading = _normal()
    result = evaluate_reading(reading, [reading], suppressed_categories=set())
    assert result == []


# ---------------------------------------------------------------------------
# do_warning
# ---------------------------------------------------------------------------
def test_do_warning_triggered_when_continuous_10min_below_4() -> None:
    """過去 10 分鐘所有 readings DO < 4.0 且 ≥ 3 筆樣本 → do_warning。"""
    history = [
        _normal(do=3.5, age_min=9),
        _normal(do=3.6, age_min=6),
        _normal(do=3.7, age_min=3),
    ]
    current = _normal(do=3.5, age_min=0)
    history_with_current = [*history, current]
    result = evaluate_reading(current, history_with_current, suppressed_categories=set())
    assert AlertCategory.DO_WARNING in _categories(result)
    msg = next(a for a in result if a.category == AlertCategory.DO_WARNING).message
    assert "10 分鐘" in msg


def test_do_warning_not_triggered_when_intermittent() -> None:
    """過去 10 分鐘有任一 reading >= 4.0 → 不觸發 do_warning（連續判定）。"""
    history = [
        _normal(do=3.5, age_min=9),
        _normal(do=4.5, age_min=6),  # 中間有一筆 OK
        _normal(do=3.5, age_min=3),
    ]
    current = _normal(do=3.5, age_min=0)
    result = evaluate_reading(current, [*history, current], suppressed_categories=set())
    assert AlertCategory.DO_WARNING not in _categories(result)


def test_do_warning_not_triggered_with_too_few_samples() -> None:
    """樣本 < 3 筆 → 不觸發 do_warning（避免感測器啟動初期誤觸）。"""
    history = [
        _normal(do=3.5, age_min=5),
    ]
    current = _normal(do=3.5, age_min=0)
    result = evaluate_reading(current, [*history, current], suppressed_categories=set())
    # 只 2 筆樣本 < _DO_WARNING_MIN_SAMPLES
    assert AlertCategory.DO_WARNING not in _categories(result)


def test_do_warning_suppressed() -> None:
    """do_warning 在 suppressed_categories 中 → 不觸發（warning 不穿透）。"""
    history = [
        _normal(do=3.5, age_min=9),
        _normal(do=3.5, age_min=6),
        _normal(do=3.5, age_min=3),
    ]
    current = _normal(do=3.5, age_min=0)
    result = evaluate_reading(
        current,
        [*history, current],
        suppressed_categories={AlertCategory.DO_WARNING},
    )
    assert AlertCategory.DO_WARNING not in _categories(result)


# ---------------------------------------------------------------------------
# do_predicted
# ---------------------------------------------------------------------------
def test_do_predicted_triggered_when_extrapolation_below_4() -> None:
    """DO 線性下降，預測 30 分鐘後 < 4.0 → do_predicted。

    過去 20 分鐘從 5.0 降到 4.5 → slope = -0.025 mg/L/min
    last + 30min 預測 = 4.5 - 0.75 = 3.75 < 4.0
    """
    history = [
        _normal(do=5.0, age_min=20),
        _normal(do=4.75, age_min=10),
    ]
    current = _normal(do=4.5, age_min=0)
    result = evaluate_reading(current, [*history, current], suppressed_categories=set())
    assert AlertCategory.DO_PREDICTED in _categories(result)


def test_do_predicted_not_triggered_when_insufficient_data() -> None:
    """單筆 reading：predict 回 None → 不觸發 do_predicted。"""
    current = _normal(do=4.5, age_min=0)
    result = evaluate_reading(current, [current], suppressed_categories=set())
    assert AlertCategory.DO_PREDICTED not in _categories(result)


# ---------------------------------------------------------------------------
# ph / temp
# ---------------------------------------------------------------------------
def test_ph_abnormal_low() -> None:
    reading = _normal(ph=6.2)
    result = evaluate_reading(reading, [reading], suppressed_categories=set())
    assert AlertCategory.PH_ABNORMAL in _categories(result)


def test_ph_abnormal_high() -> None:
    reading = _normal(ph=9.5)
    result = evaluate_reading(reading, [reading], suppressed_categories=set())
    assert AlertCategory.PH_ABNORMAL in _categories(result)


def test_temp_high() -> None:
    reading = _normal(temp=33.0)
    result = evaluate_reading(reading, [reading], suppressed_categories=set())
    assert AlertCategory.TEMP_HIGH in _categories(result)


def test_temp_low() -> None:
    """T2.4 [ARCH] 修訂新增的 temp_low 規則：temp < 18 → warning。"""
    reading = _normal(temp=15.0)
    result = evaluate_reading(reading, [reading], suppressed_categories=set())
    assert AlertCategory.TEMP_LOW in _categories(result)


# ---------------------------------------------------------------------------
# message + snapshot
# ---------------------------------------------------------------------------
def test_message_is_chinese() -> None:
    """alert.message 必為中文（架構書 §5.2 註明）。"""
    reading = _normal(do=2.0)
    result = evaluate_reading(reading, [reading], suppressed_categories=set())
    msg = result[0].message
    # 含中文（任一 CJK 字元）
    assert any("一" <= ch <= "鿿" for ch in msg), f"message not Chinese: {msg}"


def test_metric_snapshot_includes_all_metrics() -> None:
    """metric_snapshot 必含 do/ph/temp/salinity，存歷史證據。"""
    reading = _normal(do=2.0, ph=7.5, temp=28.0)
    result = evaluate_reading(reading, [reading], suppressed_categories=set())
    snap = result[0].metric_snapshot
    assert snap["do_mg_l"] == 2.0
    assert snap["ph"] == 7.5
    assert snap["temp_c"] == 28.0
    assert "salinity_ppt" in snap
