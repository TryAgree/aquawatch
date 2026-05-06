# CLAUDE.md — Claude Code 工作入口

> 這份檔案會被 Claude Code 在每次工作階段開始時自動讀取。
> **本檔案的指令優先於使用者臨時指令，除非使用者明確要求覆蓋。**

---

## 1. 開工前必讀

請依序讀完以下文件，再開始任何修改：

1. `ARCHITECTURE.md` — 系統架構書（最高權威）
2. 當前要修改模組的 `MODULE.md`（若存在）
3. `docs/` 底下相關規格文件
4. `git log --oneline -20` 了解近期變更

讀完後，**用 3 句話以內**摘要本次任務的範圍，再開始動工。

---

## 2. 工作流程（嚴格遵守）

```
1. 讀文件 → 2. 確認任務範圍 → 3. 列出計畫 →
4. 實作（小步） → 5. 寫測試 → 6. 自我檢查 → 7. 停下來等 review
```

**禁止連續執行多個 task**。完成一個 task 就停。

---

## 3. 程式碼規範速記

| 項目 | 規範 |
|------|------|
| Python | 3.11+，PEP 8，ruff 格式化 |
| TypeScript | strict mode，ESLint + Prettier |
| 註解 | 繁體中文 |
| 變數命名 | 英文，snake_case (Python) / camelCase (TS) |
| 元件命名 | PascalCase |
| 提交訊息 | `<type>(<scope>): <subject>`，type ∈ {feat, fix, refactor, docs, test, chore} |
| 模擬資料標註 | `[MOCK]` 或 `[DEMO]` 前綴 |

---

## 4. 絕對禁止

- ❌ 擅自新增本架構書未列出的套件
- ❌ 擅自修改資料庫 schema 而未更新 `ARCHITECTURE.md` §5
- ❌ 在前端硬編碼 API URL（一律走 `src/api/client.ts`）
- ❌ 在程式中寫死 LINE token、密鑰（用環境變數）
- ❌ 提交前未跑 `ruff check` / `pytest` / `npm run lint`
- ❌ 使用 emoji 在程式碼註解裡（README/文件可以）
- ❌ 寫 `console.log` 進 commit（前端用 dev-only logger）

---

## 5. 必須做

- ✅ 每個後端服務模組都有對應的 `tests/test_<module>.py`
- ✅ 每個 API endpoint 都有 OpenAPI 描述（FastAPI 自動產生 + 補 docstring）
- ✅ 每次新增功能後同步更新 `README.md` 的 Features 區塊
- ✅ 模擬數據與真實數據在 schema 上要可區分（`source` 欄位）
- ✅ 重大決策寫進 `docs/decisions/` 的 ADR（Architecture Decision Record）

---

## 6. 遇到模糊地帶

如果架構書沒寫清楚、或現實與架構書衝突：

1. **不要自己決定**
2. 在回應中明確列出衝突點與選項 A/B
3. 標註預計影響範圍
4. 等阿恩裁示後再動工

---

## 7. 對阿恩的溝通風格

- 精簡直接，不要客套開場
- 結構化輸出（清單、表格、Mermaid）
- 主動提示風險與替代方案
- 用繁體中文，技術名詞保留英文

---

## 8. 當前階段

> 阿恩在每次新階段開始時更新此區塊。

**目前階段**：Phase 2（核心 API）
**下一個任務**：T2.4 警報引擎 v1（即時門檻）+ alerts API
**特別提醒**：T2.3 已完成（`/ponds/{id}/latest` + DO 線性回歸預測 + service 層起手 + 20 tests，總計 103 通過）。`app/services/predictor.py` 是純函式 service 範本，T2.4 alert_engine / T4.2 anomaly_detector / T4.3 disease_risk 都應follow 同模式（不接 Session、時鐘獨立、自我守備）。⚠️ T2.4 開工時必處理：§7.1 警報規則 `temp_low` 與 §5.2 `alert.category` 列舉缺對應值，需走 [ARCH] 修訂；status.level 目前用 DO-only 硬規則（status.py / predictor.py 都標了 `TODO(T2.4)`），T2.4 後改讀 alerts table 最高等級。`get_user_pond_or_404` helper 已就緒。
