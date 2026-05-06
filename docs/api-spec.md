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
| `VALIDATION_ERROR` | 422 | Pydantic schema 驗證失敗（缺欄位、型別錯、enum 不合法、`extra='forbid'` 攔截多餘欄位等） |
| `POND_NOT_FOUND` | 404 | `/ponds/{id}` 找不到，或他人資源（IDOR 防線：不洩漏存在性） |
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
