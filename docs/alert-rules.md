# 警報規則表

> 本文件展開架構書 §7 的細節。實作於 [`backend/app/services/alert_engine.py`](../backend/app/services/alert_engine.py)，由純函式 `evaluate_reading()` 評估。

---

## T2.4 已實作（6 個規則）

| Rule | category | level | 觸發條件 | 訊息範本（中文） |
|------|----------|-------|----------|-----------------|
| `do_critical` | `do_critical` | critical | DO < 3.0 mg/L（瞬時，**穿透去抖動**） | `溶氧危急：目前 {do:.1f} mg/L（< 3.0），請立即開水車或換水` |
| `do_warning` | `do_warning` | warning | DO < 4.0 mg/L 連續 10 分鐘且 ≥ 3 筆樣本 | `溶氧偏低：過去 10 分鐘平均 {avg:.1f} mg/L 持續低於 4.0，建議開水車` |
| `do_predicted` | `do_predicted` | warning | `predict_do_30min(...) < 4.0`（線性外推） | `溶氧趨勢警示：預計 30 分鐘後降至 {pred:.1f} mg/L，請預先準備` |
| `ph_abnormal` | `ph_abnormal` | warning | pH < 6.5 或 > 9.0（瞬時） | `pH 異常：目前 {ph:.1f}（正常 6.5-9.0）` |
| `temp_high` | `temp_high` | warning | temp > 32°C（瞬時） | `水溫過高：目前 {temp:.1f}°C（> 32），蝦類熱緊迫風險上升` |
| `temp_low` | `temp_low` | warning | temp < 18°C（瞬時） | `水溫過低：目前 {temp:.1f}°C（< 18），代謝下降風險` |

訊息範本對應水產養殖學課程 + 業界 SOP；T4.3 病害規則建立後可再校準。

---

## T4.x 占位（enum 已存在但 evaluate_reading 不產生）

| Rule | category | level | 來源 |
|------|----------|-------|------|
| `anomaly` | `anomaly` | info | T4.2 Isolation Forest 模組 |
| `disease_risk` | `disease_risk` | warning | T4.3 病害規則引擎 |

---

## 去抖動（架構書 §7.2）

- **粒度**：per `(pond_id, category)`
- **視窗**：30 分鐘
- **cutoff 錨點**：`reading.measured_at - 30min`（不依賴 server now）
- **resolved 也算**：避免「resolve 後立刻重複觸發」
- **critical 穿透**：`do_critical` 不被去抖動限制

> **為什麼 critical 不去抖動**：架構書 §1 痛點 #1 是凌晨缺氧暴斃，30 分鐘的去抖動限制 critical 等於警報系統「偽裝在保護」實際沒在保護。當蝦命關天，去抖動讓步。

## 同 batch 內去抖動（D5=A）

POST `/readings/batch` 在 batch 內逐筆評估時，suppressed set 隨每筆觸發累加，避免同 batch 內 1000 筆 reading 都符合 do_warning 卻產生 1000 個重複 alerts。critical 仍穿透。

---

## metric_snapshot

每個 alert 寫入時保存當下完整水質快照：

```json
{
  "do_mg_l": 2.5,
  "ph": 7.9,
  "temp_c": 28.4,
  "salinity_ppt": 18.0,
  "predicted_do_30min": 2.1
}
```

`predicted_do_30min` 僅在歷史資料 ≥ 2 筆且 var(x) > 0 時存在（否則略過）。
