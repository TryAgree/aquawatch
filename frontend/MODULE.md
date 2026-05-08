# Frontend MODULE.md — 前端開發守則

> 本文件繼承自 `ARCHITECTURE.md`。如有衝突以架構書為準。

---

## 技術棧（鎖定）

- **框架**：React 19 + Vite 8（@vitejs/plugin-react，Babel）
- **語言**：TypeScript 6.0 strict mode（含 `noUncheckedIndexedAccess` / `noImplicitOverride`）
- **樣式**：Tailwind CSS v3 + 自訂設計 tokens（CSS 變數）
- **字型**：Inter（400/500/600/700）+ JetBrains Mono（400/500），透過 `@fontsource` 本地引入
- **狀態管理**：Zustand（T3.2 加入）
- **HTTP**：axios（T3.2 加入）
- **路由**：React Router v6（T3.3 加入）
- **圖表**：Recharts（T3.4 加入）
- **測試**：Vitest + Testing Library + jsdom
- **套件管理**：`pnpm`（鎖 `packageManager: pnpm@11.0.8`）
- **UI 元件庫**：自刻為主，shadcn/ui 在 T3.3 起加入（Dialog / Dropdown / Sonner / Tooltip / Tabs）

### 常用指令備忘（皆需在 `frontend/` 內執行）

```bash
pnpm install              # 安裝依賴
pnpm dev                  # 啟動開發 server（http://localhost:5173）
pnpm build                # production 編譯
pnpm preview              # 預覽 build 結果
pnpm lint                 # ESLint（max-warnings 0）
pnpm format               # Prettier 寫入
pnpm typecheck            # tsc -b --noEmit
pnpm test                 # vitest run
pnpm test:watch           # vitest 互動式
pnpm test:ui              # vitest UI
```

---

## 設計系統規約

### 1. 配色 token 使用準則

- **Single source of truth**：所有顏色定義於 [`src/styles/tokens.css`](src/styles/tokens.css) 的 CSS 變數。改色只動本檔一處。
- **Tailwind 透過 `var(--xxx)` 引用**：`tailwind.config.js` 的 `theme.extend.colors` 不寫死 hex，全部寫 `var(--bg-base)` 等。
- **元件層使用 Tailwind class**：`bg-bg-elevated`、`text-text-primary`、`border-border-subtle` 等。**禁止 hex hardcode** 在 JSX / CSS Module。
- **唯一例外**：showcase / 文件中為了顯示「色票對照」可寫 hex 字面（讓使用者看到實際值）。

#### Token 健康度規則：必有兩處使用

**每個 CSS token 必須至少有 2 處使用點。** 只用一次的 token 應該寫成 inline value 而非 token；累積無人使用的 token 是 design system 腐爛的早期徵兆（leading indicator）。

- 新增 token 時請先想「第二個使用場景在哪」，找不到就先別加
- 既有 token 若 PR 後降為單點使用，加 `// TODO(T6.x): orphan token, consider inlining or finding 2nd usage`
- 範例（T3.1.1-A2 落地）：`--accent-glow` / `--status-warning-glow` / `--status-critical-glow` 三個 glow token 各有兩處使用點 —— PondCard 內 `<DropSparkline>` end-point ring（normal/warning/critical 三狀態各掛一張）+ `Sparkline Patterns` showcase 平行展示。stroke + glow 配對在元件層形成對稱模式，而非單一 critical 特例

#### 暫時單點處理流程

新加 token 若預計在後續 task 才會被第二處使用，必須：

1. **記錄到當前 ADR audit 表**（標 ⚠️ 暫時單點）
2. **註明預計激活的 task** 與激活方式
3. **task 完成後立即重做 audit**，將該 token 升級為 ✅ 或刪除

暫時單點 token 上限：**任何時刻不得超過 5 組**。超過則代表 design system 的設計過度超前實作，應審視是否回收。

當前 baseline（T3.1.1-A2，見 [`docs/decisions/0004-token-audit-baseline.md`](../docs/decisions/0004-token-audit-baseline.md)）：4 組暫時單點，預計 T3.3 + T3.4 完成後降至 0。

#### Pond Card 設計規則（T3.1.1-A2 落地）

PondCard 是 Dashboard 主視覺元件，三狀態（normal/warning/critical）視覺契約如下：

| 元素 | normal | warning | critical |
|------|--------|---------|----------|
| 左側 indicator bar | 不顯示 | `bg-status-warning` | `bg-status-critical` |
| StatusDot | normal 綠 | warning 黃 | critical 紅 + `animate-status-pulse` |
| DO 主數字色 | `text-text-primary` | `text-status-warning` | `text-status-critical` |
| **Sparkline** | **必有** (accent-primary + accent-glow) | **必有** (status-warning + warning-glow) | **必有** (status-critical + critical-glow) |
| Alert metadata | 不顯示 | `text-status-warning` 文字 | `text-status-critical` 文字 |

**重點：Sparkline 是三狀態 PondCard 的標配元素，不是 critical 限定。** 三張 Card 都掛
`<DropSparkline level={status} data={...} />`，stroke + glow 配對保持一致。理由：

- **資訊密度對稱**：三池都顯示趨勢，使用者不用「為了看趨勢而切換 status」
- **token 健康**：每個 glow token 至少在「三 Card 之一 + showcase」兩處使用，不會有 orphan
- **視覺穩定**：警示池和正常池的卡片結構一致，差異只在配色 + indicator bar，掃視時不需重新適應佈局

#### Dashboard Layout 規約（T3.1.2 落地）

| 規約 | 值 | 對應實作 |
|------|----|---------|
| Sticky nav | 永久存在於所有 pages，64px 高 | `components/layout/Header.tsx` |
| 主內容區寬度上限 | `max-w-[1440px] mx-auto` | hero / spec / 任何 page 容器 |
| 主內容區水平 padding | `px-8 lg:px-12` | 同上 |
| 區塊間距基準 | `space-y-6`（24px） | hero 內 grid → chart |
| 響應式斷點 | `md` (768px) / `lg` (1024px) | PondCard grid `md:grid-cols-3` |
| Tab active 視覺 | `border-b-2 border-accent-primary` | Header tabs |
| Tab active ARIA | `aria-current="page"` | Header tabs |

**無障礙原則**：所有狀態變化（active tab / pulse alert / disabled button）必須**同時用視覺 + ARIA 屬性表達**。視覺給看得見的人，ARIA 給輔助科技。範例：

- Tab active：`border-b-2 border-accent-primary`（視覺）+ `aria-current="page"`（ARIA）
- StatusDot critical：`animate-status-pulse`（視覺）+ `role="status" aria-label="status critical"`（ARIA）
- Bell badge：`bg-status-critical` 紅點（視覺）+ `aria-label="Notifications (2 open)"`（ARIA）

### 2. 自刻 vs shadcn/ui 邊界

| 類別 | 來源 | T3.x 階段 |
|------|------|----------|
| Card / Badge / Button / Input / MetricDisplay / StatusDot / Sparkline | **自刻** | T3.1 起手（Card + Button + StatusDot） |
| Dialog / Dropdown Menu / Sonner（toast）/ Tooltip / Tabs | **shadcn/ui** | T3.3 才裝 |

**理由**：
- 自刻是專案視覺的核心（Linear × 海洋監控），需高度客製。shadcn 拷進來反而要大改。
- shadcn 對需要「無障礙 + 鍵盤導航 + 焦點管理」的元件（Dialog 等）成熟度高，不重造輪子。
- T3.1 不裝 shadcn 是 YAGNI；T3.3 Dashboard 需要 toast 才裝。

### 3. 動效原則

- **基準**：`transition-colors duration-200`（200ms ease-out）。`tokens.css` 已設定 `transition` 預設值。
- **警報**：critical 等級用 `animate-alert-pulse`（光暈擴散，2s cubic-bezier；見 `tailwind.config.js` keyframes）。
- **警示語境**禁用 Tailwind 內建 `animate-pulse`（淡入淡出語意不符警示）。
- **例外（T3.3 落地）**：loading skeleton 可用 Tailwind 內建 `animate-pulse` —— 中性灰呼吸感、非警示語境（見 `LoadingCard`）。
- **禁用**：彈跳（spring）、bounce、過長 transition（> 300ms）。Linear 風格走克制路線。

### 4. 排版規格

- **字型階層**：
  - `text-3xl font-semibold`：頁標題
  - `text-lg font-semibold`：區塊標題
  - `text-base`：body
  - `text-sm text-text-secondary`：次要說明
  - `text-xs text-text-tertiary`：metadata / footer
- **數字一律用 `.num` class**（套用 JetBrains Mono + `tabular-nums`），即使在 sans-serif body 內。例：`<span className="num">5.83 mg/L</span>`。
- **間距系統**：Tailwind 預設 4px base。Card 內 padding `p-6`、區塊間 `mb-16`、元素間 `gap-3`。

### 5. Async Query / API 慣例

詳見下方 §6 資料層架構章節。要點：
- **HTTP 一律走 `src/api/client.ts`** axios instance。**禁止**直接 `fetch()` 或在元件內手寫 URL。
- **資料 fetching 走 Zustand store**。元件不直接 await API。
- **錯誤處理**：response interceptor 自動 unwrap envelope → throw `ApiError`（type-safe）。

### 6. 資料層架構（T3.2 落地）

```
                         ┌───────────────────────┐
                         │      Component        │
                         │   (read-only state)   │
                         └─────────┬─────────────┘
                                   │ useStore(...)
                         ┌─────────▼─────────────┐
                         │   Zustand Store       │  ← state + actions
                         │  (ponds/alerts/ui)    │
                         └─────────┬─────────────┘
                                   │ loadPonds() / refresh / resolveAlert
                         ┌─────────▼─────────────┐
                         │   src/api/*.ts        │  ← endpoint 函式
                         │ (ponds/readings/...)  │
                         └─────────┬─────────────┘
                                   │ apiClient.{get,post,patch}
                         ┌─────────▼─────────────┐
                         │  src/api/client.ts    │  ← axios + interceptors
                         │  (envelope unwrap)    │
                         └─────────┬─────────────┘
                                   │ HTTP
                              backend (FastAPI)
```

#### 分層職責

| 層 | 職責 | 不做 |
|----|------|------|
| Component | 讀 store 渲染 UI；觸發 store action | 不直接 fetch / 不直接接 axios |
| Store (Zustand) | 狀態快取 + actions（load/refresh/CRUD） | 不直接組 URL / 不解析 envelope |
| `src/api/*.ts` | 純函式封裝 endpoint，型別嚴格對應 | 不持狀態 / 不轉 case / 不存 cache |
| `src/api/client.ts` | axios instance、env baseURL、envelope unwrap、ApiError throw | 不混業務邏輯 |

#### 鐵律

1. **元件絕不直接 fetch**：所有 HTTP 走 `src/api/*.ts` → store。違反者 PR reject。
2. **欄位名保留 backend snake_case**（[ADR-0005](../docs/decisions/0005-frontend-snake-case-from-backend.md)）：不做 case 轉換。
3. **每支 API 函式上方標 `CONTRACT: backend/...:func_name`**：後端改路徑時 grep `CONTRACT:` 找前端對應位置。
4. **錯誤統一走 `ApiError`**：interceptor 把 envelope `{error:{code,message}}` 轉成 type-safe instance；元件層用 `instanceof ApiError` 判斷。
5. **`apiClient` baseURL 走 `import.meta.env.VITE_API_BASE_URL`**：fallback `http://localhost:8000/api/v1`（防 .env 丟失）。
6. **不做 client-side caching**（T3.2 D4=A 裁示）：YAGNI；T3.5 之後若需要再評估 React Query / SWR。

#### Store action 命名（T3.2 D3=B 裁示）

| 動詞 | 語意 |
|------|------|
| `loadX` | 若 state 為空才 fetch；已有資料 noop（首屏避免重抓） |
| `refreshX` | 強制 fetch（manual refresh / mutation 後同步） |
| domain-specific | `selectPond(id)` / `resolveAlertById(id)` 等業務動作 |
| `clearError` | 重置 error state |

#### URL 是 source of truth（T3.3 落地）

Active page-level state（active pond / 篩選器 / 排序 等）以 **URL searchParams** 為 single source of truth：

- 元件 `useSearchParams()` 讀 URL → `useEffect` 同步進 store（**單向**）
- 使用者操作 → `setSearchParams()` 改 URL → 上述 effect 自動同步 store
- **不雙向更新**：避免 store ↔ URL 互推導致無限迴圈
- 益處：分享連結 / 重整保留 / Back 按鈕語意正確 / SEO friendly

實作模板：見 `src/pages/Dashboard.tsx`（`?pond=N` 與 `usePondsStore.activePondId` 同步）。

#### Polling 慣例（T3.3 落地，T3.5 visibility 升級）

- **間隔**：30s（30000ms），由 `useDashboardPolling` hook 統一驅動
- **AbortController 守備**：每次 tick 建立新 controller；切池或 unmount 時 abort 舊 request
  - 避免「使用者快速切 tab，舊 pond 的 polling response 蓋掉新 pond 畫面」
  - axios client 函式（`listReadings` / `getPondLatest`）接 `signal?: AbortSignal` optional 參數
- **Tab visibility 暫停（T3.5 D5=A）**：`visibilitychange` listener 在 `document.visibilityState === "hidden"` 時 `clearInterval + abort`；切回時立即 `onRefresh` + 重啟 interval。最省資源、不錯過資料
- **不引入** React Query / SWR（T3.2 D2=A 裁示）

#### Metric → token mapping（T3.4 落地）

`<MetricChart metric="...">` 三狀態配色由 token 直接驅動：

| metric | stroke / 色彩 token | 單位 | Y 軸 domain |
|--------|--------------------|------|-------------|
| `do`   | `var(--chart-do)` | `mg/L` | `[0, 12]` + critical zone (DO < 4.0) |
| `ph`   | `var(--chart-ph)` | （無） | `[0, 14]` |
| `temp` | `var(--chart-temp)` | `°C` | `auto` |

`?range=1h|24h|7d` 走 URL searchParams（與 active pond `?pond=N` 同 pattern：URL 是 source of truth）。

#### Toast 規約（T3.5 落地）

- **Single source**：用 `sonner`（`<Toaster theme="dark" position="top-right" richColors closeButton>` 在 `main.tsx` 掛一次）
- **不混 native** `alert()` / `window.alert` / `confirm`
- **三層語意**：
  - `toast.success("已標記處理")` — 成功 mutation feedback
  - `toast.error(message, { duration: 8000 })` — 失敗或 critical 警報；duration 拉長給使用者讀
  - `toast.warning(message, { duration: 5000 })` — warning 警報
  - `info` 級警報不 toast（噪音控制）
- **與 inline error 並存**：toast 自動消失，inline 不丟失資訊；大型 mutation feedback 兩者並掛
- **新警報自動 toast**：`useNewAlertsToast` 訂閱 `useAlertsStore.openAlerts`：
  - 初次載入靜默（用 `useRef` 標 `isInitialLoad`）
  - 後續 polling 引入新 alert ID set → diff 找新增者觸發 toast
- **樣式覆寫**：`toastOptions.classNames` + `!` 強制覆寫 sonner inline style，對齊 `--bg-overlay` / `--border-default`

#### Empty states 文案（T3.5 落地）

統一文案常數：`src/lib/emptyStates.ts`
- `EMPTY_NO_READINGS` — 池無 readings：「等待感測器資料中…」
- `EMPTY_NO_OPEN_ALERTS` — 池無未處理警報：「✓ 目前無未處理警報」
- `EMPTY_NO_FILTER_RESULTS` — 全列表頁無結果：「此篩選條件下無警報」
- `EMPTY_INSUFFICIENT_TREND` — chart < 2 點：「尚無足夠讀數可繪製趨勢（需至少 2 筆）」

新加 empty state 場景必須走此檔，避免散落多份文案。

#### 測試組織約定（T3.4 補強）

- **元件 + page 測試**：與被測檔案同層 `*.test.tsx`，用 Vitest + Testing Library
- **MemoryRouter 包裝**：含 `<Link>` / `useSearchParams` / `useParams` 的元件測試必須包 `<MemoryRouter>` 或 `<MemoryRouter><Routes>...</Routes></MemoryRouter>`
- **Recharts mock**（src/test-setup.ts）：`ResponsiveContainer` 在 jsdom 量到 0×0 不渲染 children；mock 改為 `cloneElement` 注入固定 `width=600 height=300` props，讓 `<LineChart>` 等 Recharts primitive 在測試中正常輸出 SVG
- **Store reset**：page-level test 在 `beforeEach` 重置 Zustand store state，避免跨 test 殘留

#### Page 元件職責（T3.3 落地）

Page 元件（`src/pages/*.tsx`）只組合 store + 元件，**不持業務邏輯**：

- ✅ 讀 store / 派發 action / 同步 URL ↔ store
- ✅ 組合 `<Header>` + 多個 `<PondCard>` + `<MetricChart>`
- ❌ 不直接呼叫 `apiClient` / 寫 fetch URL
- ❌ 不持 domain logic（如 alert severity 排序 → 移到 PondCard 內 helper）
- ❌ 不做 case 轉換或 schema reshape

複雜 hook 抽到 `src/hooks/useXXX.ts`（例：`useDashboardPolling`）。

---

## 目錄結構

```
frontend/src/
├── main.tsx              # ReactDOM root + 字型 + globals.css import
├── App.tsx               # T3.1: showcase；T3.3 起改路由
├── pages/                # T3.3+: Dashboard / PondDetail / Alerts / Reports
├── components/
│   ├── ui/               # 自刻基礎元件（Card / Button / StatusDot / ...）
│   ├── charts/           # T3.4: Sparkline / MetricChart（Recharts wrapper）
│   └── layout/           # T3.3: Header / Sidebar
├── stores/               # T3.2: Zustand stores
├── api/                  # T3.2: axios client + endpoint hooks
├── hooks/                # 共用自訂 hooks
├── lib/                  # cn() 等工具
├── types/                # TypeScript 型別
└── styles/
    ├── tokens.css        # ⚠ Single source of truth — 改色只動這裡
    └── globals.css       # Tailwind layers + reset
```

---

## 開發守則

1. **註解語言**：繁體中文，技術名詞保留英文。
2. **變數命名**：英文，camelCase（變數）/ PascalCase（元件、類別、type）。
3. **TypeScript strict mode 必開**：不允許 `any`，未知型別用 `unknown`。
4. **不在前端硬編碼 API URL**：一律走 `src/api/client.ts`（T3.2 起）。
5. **不寫 `console.log` 進 commit**：開發時用 dev-only logger。
6. **commit 前**：`pnpm lint` + `pnpm typecheck` + `pnpm test` 必須通過。

---

## 與 backend 的工作分離

| 項目 | backend | frontend |
|------|---------|----------|
| 套件管理 | `uv`（Python） | `pnpm`（Node.js） |
| Lockfile | `uv.lock` | `pnpm-lock.yaml` |
| 啟動 | `uv run uvicorn ...` | `pnpm dev` |
| 測試 | `uv run pytest` | `pnpm test` |
| Lint | `uv run ruff check .` | `pnpm lint` |
| 走的是 | `localhost:8000` API | `localhost:5173` UI |

**不混用工具鏈**：backend dev 在 `backend/` 內、frontend dev 在 `frontend/` 內。CI 兩條獨立 pipeline。

---

## 任務追蹤

當前任務見 `ARCHITECTURE.md` §10。每完成一個 task 就停下等 review，**禁止連續執行多個 task**（CLAUDE.md §2）。
