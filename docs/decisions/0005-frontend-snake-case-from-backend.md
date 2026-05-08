# ADR-0005: Frontend types preserve backend snake_case (no case conversion)

- **狀態**：Accepted
- **日期**：2026-05-08
- **決策者**：阿恩
- **參考**：
  - `frontend/src/types/api.ts`（contract types）
  - `frontend/MODULE.md` §6 資料層架構
  - 後端 Pydantic schemas：`backend/app/schemas/{pond,reading,alert,latest}.py`
  - T3.2 commit

---

## 背景（Context）

T3.2 開始建前端資料層時，必須決定一個低調但長期影響大的事：**前端拿到後端 JSON 後是否做 snake_case → camelCase 轉換**。

多數前端團隊（特別是已 TypeScript 化的）會在 fetch 邊界做轉換，理由通常是：
- "JS 慣例 camelCase"
- "前端社群工具預期 camelCase"

但對 **AquaWatch** 來說：
- backend 是 single source of truth（FastAPI + Pydantic schema 驅動 API contract）
- 後端用 snake_case（PEP 8）
- 前端是純 SPA、無 SSR、無多 client（unicorn 期不接 mobile）
- contract drift 是長期風險（schema 改欄位、前端跟不上）

---

## 決策（Decision）

**前端 types 1:1 對齊 backend Pydantic schema，欄位名保留 snake_case，不做 case 轉換。**

具體做法：
1. `src/types/api.ts` 內所有 interface 直接用 snake_case 屬性
2. axios `apiClient` 收到 response 不做 transform，直接 cast 為 type
3. 元件層、store 層使用時直接讀 `pond.do_mg_l`、`reading.measured_at` 等

---

## 優點

- **Contract 直連**：response JSON shape == TypeScript interface == Pydantic schema，三層對齊
- **零轉換成本**：runtime 無 deepConvert 開銷；新增欄位只需後端改 schema、前端加屬性
- **Audit 容易**：grep `do_mg_l` 同時抓到前後端引用，無需腦補 camelCase 對映
- **Codegen 友善**：未來若引入 OpenAPI codegen（YAGNI but possible），1:1 對映省一層 plugin
- **Drift 早期偵測**：`// CONTRACT(backend/app/schemas/xxx.py)` 註解 + grep 即可定位

---

## 缺點

- **JS 慣例衝突**：JS/TS 社群習慣 camelCase；新加入的前端工程師可能會反射性想轉
- **lint 顧慮**：若後續加入 `@typescript-eslint/naming-convention` 嚴格規則，需 explicit allow snake_case 給 interface property（properties / typeProperties）
- **單元件內混 case**：元件內的 React state（camelCase）與 API DTO（snake_case）並存，需靠 type 隔離

---

## 處理缺點的守備

- `eslint.config.js` 目前未啟用 `naming-convention`，預設 strictTypeChecked + stylisticTypeChecked 不卡 snake_case property（已驗證）
- 若未來啟用 `naming-convention`，必須顯式允許：
  ```js
  "@typescript-eslint/naming-convention": [
    "error",
    {
      selector: ["typeProperty", "objectLiteralProperty"],
      format: null, // 允許 API contract 的 snake_case
      filter: { regex: "_", match: true },
    },
  ]
  ```
- `MODULE.md` §6 寫明此決策，新人 onboarding 必讀

---

## 後果（Consequences）

- 元件層直接 `pond.volume_m3` 不需要 wrapper
- T3.4 chart 從 `reading.do_mg_l` 直取
- 若未來改變心意（例如接 mobile RN 需要轉換層），必須走新 ADR 收回此決策
- 後端改欄位名是 breaking change：grep `CONTRACT:` + 前端對應檔同步

---

## Refs

- `frontend/src/types/api.ts`
- `frontend/MODULE.md` §6 資料層架構
- 後端 schema：`backend/app/schemas/{pond,reading,alert,latest}.py`
- ADR-0001（記錄架構決策的傳統）
