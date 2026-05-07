# ADR-0003: T3.1 frontend init supersedes T1.1 skeleton placeholders

- **狀態**：Accepted
- **日期**：2026-05-07
- **決策者**：阿恩
- **參考 commits**：
  - 占位來源：T1.1 commit `90599d0` (chore: initial project skeleton)
  - 取代來源：T3.1（本 ADR 對應 commit）

---

## 背景（Context）

T1.1 在建立目錄結構時於 `frontend/src/` 下建了 12 個占位檔（每個僅含一行 TODO 註解）。T3.1 開始實作前端時需用 `pnpm create vite@latest . --template react-ts` 初始化，**Vite 模板會生成自己的 `main.tsx`、`App.tsx`、`vite-env.d.ts` 等檔案**，與既有占位檔在同樣路徑衝突。

按 CLAUDE.md「不無故刪除前人 commit 的成果」精神，刪除占位檔前先以 ADR 形式留下完整備份。

---

## 決策（Decision）

刪除以下 12 個占位檔，被 T3.1 的 Vite + React + Tailwind 設定取代：

```
frontend/src/App.tsx                   →  Vite 模板 + T3.1 showcase 取代
frontend/src/main.tsx                  →  Vite 模板 + T3.1 字型/globals.css import 取代
frontend/src/components/AlertBadge.tsx →  T3.1 不重建（T3.3 Dashboard 才需要）
frontend/src/components/MetricChart.tsx →  T3.4 才實作（Recharts）
frontend/src/components/PondCard.tsx   →  T3.3 才實作；T3.1 showcase 暫展示其視覺
frontend/src/components/RiskGauge.tsx  →  T4.4 才實作
frontend/src/pages/Alerts.tsx          →  T5.5 才實作
frontend/src/pages/Dashboard.tsx       →  T3.3 才實作
frontend/src/pages/PondDetail.tsx      →  T3.4 才實作
frontend/src/pages/Reports.tsx         →  T5.5 才實作
frontend/src/api/.gitkeep              →  Vite + Tailwind 設定後不需保留空目錄
frontend/src/hooks/.gitkeep            →  同上
frontend/src/stores/.gitkeep           →  同上
frontend/src/types/.gitkeep            →  同上
```

---

## 占位內容快照（pre-deletion）

所有占位檔內容均為**單行 TODO 註解**，格式：

```typescript
// TODO: 實作 <元件名>，參見 ARCHITECTURE.md §<章節>
```

例：
- `App.tsx`：`// TODO: 實作 App 根元件（路由設定），參見 ARCHITECTURE.md §9、Phase 3 T3.1`
- `pages/Dashboard.tsx`：`// TODO: 實作 Dashboard 多池總覽頁，參見 ARCHITECTURE.md §9.1、Phase 3 T3.3`
- `pages/PondDetail.tsx`：`// TODO: 實作 PondDetail 單池詳情頁，參見 ARCHITECTURE.md §9.2、Phase 3 T3.4`
- `pages/Alerts.tsx`：`// TODO: 實作 Alerts 警報中心頁，參見 ARCHITECTURE.md §9.3、Phase 5 T5.5`
- `pages/Reports.tsx`：`// TODO: 實作 Reports 日誌報表頁，參見 ARCHITECTURE.md §9.4、Phase 5 T5.5`
- `components/PondCard.tsx`：`// TODO: 實作 PondCard 池卡片元件，參見 ARCHITECTURE.md §9.1、Phase 3 T3.3`
- `components/MetricChart.tsx`：`// TODO: 實作 MetricChart 趨勢圖（Recharts），參見 ARCHITECTURE.md §9.2、Phase 3 T3.4`
- `components/AlertBadge.tsx`：`// TODO: 實作 AlertBadge 警報徽章，參見 ARCHITECTURE.md §9.1`
- `components/RiskGauge.tsx`：`// TODO: 實作 RiskGauge 風險儀表板元件，參見 ARCHITECTURE.md §9.2、Phase 4 T4.4`
- `main.tsx`：`// TODO: 實作 React 入口（ReactDOM.createRoot），參見 ARCHITECTURE.md §3.2、Phase 3 T3.1`
- 4 個 `.gitkeep`：空檔（保留空目錄用）

實質內容為零；占位的價值在於「建立目錄結構提示未來該放什麼」，T3.1 完成後此提示功能由實際檔案 + `frontend/MODULE.md` 取代。

---

## 後果（Consequences）

**正面**：
- Vite 模板乾淨初始化，無檔案衝突
- T3.1 結構由實際元件 + showcase 反映，不再依賴占位檔暗示
- 占位內容有 ADR 備份，符合「不擅自刪除前人成果」原則

**負面**：
- T3.3 / T3.4 / T4.4 / T5.5 開始時要重建檔案；但屆時也是新寫實際邏輯，並非真的失去什麼
- ADR 形式記錄空檔案稍顯儀式化，但保留紀律

**追蹤**：
- T3.3 重建 Dashboard / PondCard 時，可回頭 cross-ref 此 ADR 確認原 T1.1 規劃路徑
