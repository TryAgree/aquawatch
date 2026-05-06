"""Service 層：純函式商業邏輯，不依賴 SQLAlchemy Session。

# 模組清單
- predictor      ✅ T2.3 — DO 預測 / 趨勢 / 狀態判定
- alert_engine   🚧 T2.4 — 警報規則引擎（即時門檻 + 去抖動）
- disease_risk   🚧 T4.3 — 病害風險評分（規則引擎）
- anomaly_detector 🚧 T4.2 — Isolation Forest 異常偵測
- line_notifier  🚧 T5.1 — LINE Notify 警報推播

# 設計約定
- 純函式、純資料輸入輸出（避免直接吃 ORM 物件）
- 不依賴 server 時鐘的演算法用「資料端時間錨點」（如最後一筆 measured_at）
- 易於單元測試 + 未來可被前端 / CLI 重用
"""

from app.services.alert_engine import (
    AlertCandidate,
    ReadingSnapshot,
    evaluate_reading,
)
from app.services.predictor import (
    DoTrend,
    ReadingPoint,
    StatusLevel,
    compute_do_trend,
    compute_status_level,
    predict_do_30min,
)

__all__ = [
    "AlertCandidate",
    "DoTrend",
    "ReadingPoint",
    "ReadingSnapshot",
    "StatusLevel",
    "compute_do_trend",
    "compute_status_level",
    "evaluate_reading",
    "predict_do_30min",
]
