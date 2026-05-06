# API 規格

> 完整 OpenAPI schema 可在 server 啟動後於 `http://localhost:8000/docs`（Swagger UI）瀏覽。
> 本文件補充架構書 §6 中無法用 Pydantic schema 表達的部分（錯誤格式、業務語意等）。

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

## Schema 設計守則

- **input vs output datetime 不對稱**：`ReadingCreate.measured_at` 嚴格拒 naive；`ReadingRead.measured_at` 從 DB 回讀時自動補 UTC（SQLite 行為相容；PG 上自動有 tzinfo 不需補）。詳見 `app/schemas/reading.py` 註解。
- **`extra='forbid'`**：所有 Create / Update schema 都加，攔 `pond_id` / `user_id` 等不該出現在 body 的欄位。
