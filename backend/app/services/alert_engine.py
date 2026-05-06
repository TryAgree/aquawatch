"""警報引擎（純函式 service 層）。參見 ARCHITECTURE.md §7、§5.2。

# 設計原則
- 全部純函式，不依賴 ORM Session
- 不依賴 server 時鐘：去抖動 cutoff 與 do_warning 視窗皆以 reading.measured_at 為錨點
- AlertCandidate 與 ORM Alert 分離：未來若把警報送到 message queue / webhook
  引擎，純資料 dataclass 不變

# 規則表（T2.4 實作 6 個，2 個占位）
| Rule         | level    | 條件                                               |
|--------------|----------|----------------------------------------------------|
| do_critical  | critical | DO < 3.0（瞬時，**穿透去抖動**）                    |
| do_warning   | warning  | DO < 4.0 連續 10 分鐘且 ≥ 3 筆樣本                  |
| do_predicted | warning  | predict_do_30min < 4.0                            |
| ph_abnormal  | warning  | pH < 6.5 OR > 9.0                                 |
| temp_high    | warning  | temp > 32                                         |
| temp_low     | warning  | temp < 18                                         |
| anomaly      | info     | T4.2 才實作（純占位）                              |
| disease_risk | warning  | T4.3 才實作（純占位）                              |
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from app.models.alert import AlertCategory, AlertLevel
from app.services.predictor import predict_do_30min

# 門檻常數（架構書 §7.1）
_DO_CRITICAL_THRESHOLD = 3.0
_DO_WARNING_THRESHOLD = 4.0
_DO_PREDICTED_THRESHOLD = 4.0
_PH_LOW_THRESHOLD = 6.5
_PH_HIGH_THRESHOLD = 9.0
_TEMP_HIGH_THRESHOLD = 32.0
_TEMP_LOW_THRESHOLD = 18.0

# do_warning 持續判定視窗
_DO_WARNING_WINDOW = timedelta(minutes=10)
# do_warning 最少樣本數（避免感測器啟動初期僅 1-2 筆就誤觸）
_DO_WARNING_MIN_SAMPLES = 3


@dataclass(frozen=True)
class ReadingSnapshot:
    """完整水質讀數的純資料容器（不含 pond_id / id）。"""

    measured_at: datetime
    do_mg_l: float
    ph: float
    temp_c: float
    salinity_ppt: float | None = None


@dataclass(frozen=True)
class AlertCandidate:
    """警報引擎產出的候選警報（router 端轉 ORM Alert）。

    純資料 dataclass：未來若把警報送 message queue / webhook 引擎，
    這個介面不變。
    """

    category: AlertCategory
    level: AlertLevel
    message: str
    triggered_at: datetime
    metric_snapshot: dict[str, Any] = field(default_factory=dict)


def _build_snapshot(reading: ReadingSnapshot, predicted: float | None) -> dict[str, Any]:
    """建立 metric_snapshot：當下所有指標 + 預測值（若有）。"""
    snap: dict[str, Any] = {
        "do_mg_l": reading.do_mg_l,
        "ph": reading.ph,
        "temp_c": reading.temp_c,
        "salinity_ppt": reading.salinity_ppt,
    }
    if predicted is not None:
        snap["predicted_do_30min"] = predicted
    return snap


def evaluate_reading(
    reading: ReadingSnapshot,
    recent_readings: Sequence[ReadingSnapshot],
    suppressed_categories: set[AlertCategory],
) -> list[AlertCandidate]:
    """評估一筆 reading 應觸發哪些警報。

    Args:
        reading: 當前 reading（最新一筆）
        recent_readings: 過去 30 分鐘內的 readings（含 reading 本身或不含皆可，
            內部會自行 filter；時間升序）
        suppressed_categories: 過去 30 分鐘內已觸發過的 category（去抖動）

    Returns:
        新警報候選列表。critical 等級穿透 suppressed_categories（蝦命關天）。
    """
    candidates: list[AlertCandidate] = []

    # do_warning 視窗：reading.measured_at 往前 10 分鐘
    do_warning_cutoff = reading.measured_at - _DO_WARNING_WINDOW
    do_window = [r for r in recent_readings if r.measured_at >= do_warning_cutoff]

    # 預測值（給 do_predicted 用 + metric_snapshot 記錄）
    points = [(r.measured_at, r.do_mg_l) for r in recent_readings]
    predicted = predict_do_30min(points)

    snapshot = _build_snapshot(reading, predicted)

    # ----- Rule: do_critical（瞬時，**穿透去抖動**）-----
    if reading.do_mg_l < _DO_CRITICAL_THRESHOLD:
        candidates.append(
            AlertCandidate(
                category=AlertCategory.DO_CRITICAL,
                level=AlertLevel.CRITICAL,
                message=f"溶氧危急：目前 {reading.do_mg_l:.1f} mg/L（< 3.0），請立即開水車或換水",
                triggered_at=reading.measured_at,
                metric_snapshot=snapshot,
            )
        )

    # ----- Rule: do_warning（連續 10min + ≥ 3 筆樣本）-----
    if (
        AlertCategory.DO_WARNING not in suppressed_categories
        and len(do_window) >= _DO_WARNING_MIN_SAMPLES
        and all(r.do_mg_l < _DO_WARNING_THRESHOLD for r in do_window)
    ):
        avg = sum(r.do_mg_l for r in do_window) / len(do_window)
        candidates.append(
            AlertCandidate(
                category=AlertCategory.DO_WARNING,
                level=AlertLevel.WARNING,
                message=f"溶氧偏低：過去 10 分鐘平均 {avg:.1f} mg/L 持續低於 4.0，建議開水車",
                triggered_at=reading.measured_at,
                metric_snapshot=snapshot,
            )
        )

    # ----- Rule: do_predicted（線性外推 30min 後 < 4.0）-----
    if (
        AlertCategory.DO_PREDICTED not in suppressed_categories
        and predicted is not None
        and predicted < _DO_PREDICTED_THRESHOLD
    ):
        candidates.append(
            AlertCandidate(
                category=AlertCategory.DO_PREDICTED,
                level=AlertLevel.WARNING,
                message=f"溶氧趨勢警示：預計 30 分鐘後降至 {predicted:.1f} mg/L，請預先準備",
                triggered_at=reading.measured_at,
                metric_snapshot=snapshot,
            )
        )

    # ----- Rule: ph_abnormal -----
    if AlertCategory.PH_ABNORMAL not in suppressed_categories and (
        reading.ph < _PH_LOW_THRESHOLD or reading.ph > _PH_HIGH_THRESHOLD
    ):
        candidates.append(
            AlertCandidate(
                category=AlertCategory.PH_ABNORMAL,
                level=AlertLevel.WARNING,
                message=f"pH 異常：目前 {reading.ph:.1f}（正常 6.5-9.0）",
                triggered_at=reading.measured_at,
                metric_snapshot=snapshot,
            )
        )

    # ----- Rule: temp_high -----
    if (
        AlertCategory.TEMP_HIGH not in suppressed_categories
        and reading.temp_c > _TEMP_HIGH_THRESHOLD
    ):
        candidates.append(
            AlertCandidate(
                category=AlertCategory.TEMP_HIGH,
                level=AlertLevel.WARNING,
                message=f"水溫過高：目前 {reading.temp_c:.1f}°C（> 32），蝦類熱緊迫風險上升",
                triggered_at=reading.measured_at,
                metric_snapshot=snapshot,
            )
        )

    # ----- Rule: temp_low -----
    if AlertCategory.TEMP_LOW not in suppressed_categories and reading.temp_c < _TEMP_LOW_THRESHOLD:
        candidates.append(
            AlertCandidate(
                category=AlertCategory.TEMP_LOW,
                level=AlertLevel.WARNING,
                message=f"水溫過低：目前 {reading.temp_c:.1f}°C（< 18），代謝下降風險",
                triggered_at=reading.measured_at,
                metric_snapshot=snapshot,
            )
        )

    # TODO(T4.2): anomaly rule（Isolation Forest）
    # TODO(T4.3): disease_risk rule（規則引擎）

    return candidates
