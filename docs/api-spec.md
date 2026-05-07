# API 規格

> 完整 OpenAPI schema 可在 server 啟動後於 `http://localhost:8000/docs`（Swagger UI）瀏覽。
> 本文件補充架構書 §6 中無法用 Pydantic schema 表達的部分（錯誤格式、業務語意等）。

## 目錄

- [Base URL](#base-url)
- [錯誤格式（Error Envelope）](#錯誤格式error-envelope)
- [Endpoints — `/ponds`（T2.1）](#endpoints--pondst21)
- [Endpoints — `/readings`（T2.2）](#endpoints--readingst22)
- [Endpoints — `/ponds/{id}/latest`（T2.3）](#endpoints--pondsidlatestt23)
- [Endpoints — `/alerts`（T2.4）](#endpoints--alertst24)
- [Schema 設計守則](#schema-設計守則)

---

## Base URL

`/api/v1`

時間格式：ISO 8601 + UTC（架構書 §6.1）。

---

## 錯誤格式（Error Envelope）

所有錯誤回應統一格式：

```json
{
  "error": {
    "code": "SCREAMING_SNAKE_CASE_CODE",
    "message": "Human-readable description.",
    "details": [...]
  }
}
```

`details` 僅出現於 `VALIDATION_ERROR`，內容為 Pydantic 原生驗證錯誤陣列，方便 dev 除錯。

### Error Code 表

| code | HTTP | 觸發情境 |
|------|------|----------|
| `VALIDATION_ERROR` | 422 | Pydantic schema 驗證失敗（缺欄位、型別錯、enum 不合法、`extra='forbid'` 攔截多餘欄位、naive datetime 等） |
| `POND_NOT_FOUND` | 404 | `/ponds/{id}` 或子資源（readings 等）找不到，或他人資源（IDOR 防線：不洩漏存在性） |
| `BATCH_INTEGRITY_ERROR` | 422 | `/readings/batch` 寫入時 DB 端 constraint 失敗（FK / NOT NULL / UNIQUE 等）；整批 rollback，無部分資料殘留 |
| `DEMO_USER_NOT_SEEDED` | 503 | demo user 不存在；訊息含修復指令 |
| `HTTP_<status>` | 4xx/5xx | 兜底（FastAPI 拋的其他 HTTPException） |
| `INTERNAL_ERROR` | 500 | 未捕捉的例外（生產環境兜底，不洩漏 stacktrace） |

### Error Code 命名規約

- SCREAMING_SNAKE_CASE
- 名詞 + 狀態：`POND_NOT_FOUND` / `VALIDATION_ERROR` / `DEMO_USER_NOT_SEEDED`
- HTTP 狀態碼類別作為 namespace 前綴（限兜底用）：`HTTP_403`、`HTTP_500`

---

## Endpoints — `/ponds`（T2.1）

### `GET /api/v1/ponds`

列出當前 user 的所有池。

- **Response 200**：`PondRead[]`
- **Eager load**：無
- **User 隔離**：僅回當前 `current_user.id` 的池

### `GET /api/v1/ponds/{pond_id}`

單池詳情。

- **Response 200**：`PondRead`
- **Errors**：`404 POND_NOT_FOUND`（不存在或他人資源）
- **Eager load**：無
- **安全**：他人資源回 404 而非 403，避免存在性洩漏（OWASP API #1 IDOR 對策）

### `POST /api/v1/ponds`

建立新池。

- **Body**：`PondCreate`（`extra='forbid'`，含 `user_id` 等不允許欄位會被拒）
- **Response 201**：`PondRead`
- **Errors**：`422 VALIDATION_ERROR`
- **業務規則**：`user_id` 由 `get_current_user` 注入，client 不可指定

### `PATCH /api/v1/ponds/{pond_id}`

部分更新。

- **Body**：`PondUpdate`（所有欄位 Optional，`extra='forbid'`）
- **Response 200**：`PondRead`
- **Errors**：`404 POND_NOT_FOUND` / `422 VALIDATION_ERROR`
- **不允許修改**：
  - `stocked_at`：放苗日期是歷史事實，schema 直接不含此欄位 → 422
  - `id` / `user_id` / `created_at`：同上，schema 不含

> ⚠️ `species` 在 Demo 階段允許修改，方便展示「換物種對日週期模型的影響」。正式系統應禁止（生物學上不可逆）。

---

## Endpoints — `/readings`（T2.2）

### `GET /api/v1/ponds/{pond_id}/readings`

取指定池的歷史讀數，依 `measured_at` 升序。

- **Query 參數**：
  - `range`：`"1h"` / `"24h"` / `"7d"`，預設 `"24h"`。"now" 基準為 server 時鐘
  - `limit`：1 ~ 10000，預設 None（無限制）。指定時取「最近 N 筆」（DB 端先降序 limit、再升序回應）
- **Response 200**：`ReadingRead[]`
- **Errors**：`404 POND_NOT_FOUND`（IDOR）、`422 VALIDATION_ERROR`（range/limit 不合法）
- **索引**：走 `ix_readings_pond_measured (pond_id, measured_at)` 複合索引；測試用 `EXPLAIN QUERY PLAN` 守護
- **TODO(T4.1+)**：圖表縮放需要時新增 `?start=&end=` 自訂時間範圍；`?range=` 維持快捷選項

### `POST /api/v1/ponds/{pond_id}/readings`

單筆寫入。**不觸發警報**（警報引擎 T2.4 才接）。

- **Body**：`ReadingCreate`（`extra='forbid'`，`pond_id` 走 URL 不在 body；`measured_at` 必為 tz-aware）
- **Response 201**：`ReadingRead`
- **Errors**：`404 POND_NOT_FOUND`、`422 VALIDATION_ERROR`（含 naive datetime 攔截）

### `POST /api/v1/ponds/{pond_id}/readings/batch`

批次寫入，**atomic**：一筆失敗整批 rollback。

- **Body**：`{"readings": [ReadingCreate, ...]}`，1 ≤ N ≤ 1000
- **Response 201**：`ReadingRead[]`（依 id 升序）
- **Errors**：
  - `422 VALIDATION_ERROR`：Pydantic schema 失敗（含 N 超過 1000 / 0）
  - `422 BATCH_INTEGRITY_ERROR`：DB 端 constraint 失敗，整批 rollback
  - `404 POND_NOT_FOUND`：IDOR

---

---

## Endpoints — `/ponds/{id}/latest`（T2.3）

最新讀數 + DO 預測 + 趨勢 + 狀態等級。

- **Response 200**：`LatestResponse`，嚴守架構書 §6.3 結構：
  ```json
  {
    "pond_id": 1,
    "measured_at": "2026-05-06T10:23:00Z",
    "metrics": { "do_mg_l": 5.8, "ph": 7.9, "temp_c": 28.4 },
    "status": {
      "level": "normal",
      "do_trend": "stable",
      "predicted_do_30min": 5.6,
      "warnings": []
    }
  }
  ```
- **Errors**：`404 POND_NOT_FOUND`（IDOR）
- **無 readings 時**：仍回 200，所有 nullable 欄位為 `null`（資源存在但無數據；與 404「資源不存在」明確區分）。

### `status` 區塊語意

| 欄位 | 計算規則 | null 條件 |
|------|---------|-----------|
| `level` | DO < 3.0 → `critical`；3.0 ≤ DO < 4.0 → `warning`；其餘 `normal`。**TODO(T2.4)**：改用 alerts table 最高等級 | 無 readings |
| `do_trend` | 最後一筆 vs 過去 30 分鐘平均，差距 > 0.3 mg/L 標 `rising`/`falling`，其餘 `stable` | < 2 筆 / 過去 30 分鐘內無歷史樣本 |
| `predicted_do_30min` | least squares 線性回歸外推「最後一筆 measured_at + 30 分鐘」 | < 2 筆 / 所有 measured_at 相同（var(x)=0） |
| `warnings` | 當前活躍警報 keys。**T2.3 階段固定 `[]`**，TODO(T2.4) 警報引擎接通後填 | — |

### 設計細節

- `do_trend` 的 cutoff 與 `predicted_do_30min` 的時間錨點，皆以「最後一筆 measured_at」為基準，**不依賴 server now**，避免 sensor / server 時鐘漂移造成的 silent bug。
- predictor 為純函式，位於 [`app/services/predictor.py`](../backend/app/services/predictor.py)，不依賴 ORM Session，方便單元測試與未來重用。

---

---

## Endpoints — `/alerts`（T2.4）

### `GET /api/v1/alerts`

列出當前 user 的警報。JOIN Pond 守 user 隔離（IDOR）。

- **Query 參數**：
  - `status`：`open`（預設）/ `all`
  - `level`：`info` / `warning` / `critical`，省略 = 所有等級
  - `pond_id`：int，省略 = 所有池
  - `since`：ISO 8601 datetime（含時區），只回 `triggered_at >= since`；用於前端輪詢取增量
- **Response 200**：`AlertRead[]`，依 `triggered_at` 降序

### `POST /api/v1/alerts/{id}/resolve`

標記警報已處理（idempotent）。

- **Response 200**：`AlertRead`
- **Errors**：`404 ALERT_NOT_FOUND`（含 IDOR 防線）
- **idempotent**：已 resolved 再呼叫仍 200，不重設 `resolved_at`

### 警報觸發（自動）

警報引擎在 `POST /readings` 與 `POST /readings/batch` 寫入時**同 transaction 觸發**：失敗整批 rollback（含 readings）。實作於 [`app/services/alert_engine.py`](../backend/app/services/alert_engine.py)。詳細規則表 + 訊息範本見 [`alert-rules.md`](alert-rules.md)。

新增 error code：

| code | HTTP | 說明 |
|------|------|------|
| `ALERT_NOT_FOUND` | 404 | `/alerts/{id}/resolve` 找不到，或他人 alert（IDOR） |
| `READING_INTEGRITY_ERROR` | 422 | 單筆 readings 寫入時 DB 端 constraint 失敗（含警報引擎 raise） |

---

## Endpoints — `/ponds/{id}/latest` 行為更新（T2.4）

`status.level` 計算邏輯改為：

1. 若有 open alerts（`resolved_at IS NULL`）→ 回 `max(open_alerts.level)`（critical > warning > info）
2. 否則 fallback 用 `compute_status_level(latest_reading.do_mg_l)`（T2.3 邏輯，DO 門檻硬規則）
3. 兩者皆無 → `null`

`status.warnings` 改為「open alerts 的 category list」，例：`["do_critical", "ph_abnormal"]`。

---

## Schema 設計守則

- **input vs output datetime 不對稱**：`ReadingCreate.measured_at` 嚴格拒 naive；`ReadingRead.measured_at` 從 DB 回讀時自動補 UTC（SQLite 行為相容；PG 上自動有 tzinfo 不需補）。詳見 `app/schemas/reading.py` 註解。
- **`extra='forbid'`**：所有 Create / Update schema 都加，攔 `pond_id` / `user_id` 等不該出現在 body 的欄位。
