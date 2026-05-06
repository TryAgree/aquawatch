# Frontend MODULE.md — 前端開發守則

> 本文件繼承自 `ARCHITECTURE.md`。如有衝突以架構書為準。

---

## 技術棧（鎖定）

React 18 + Vite + TypeScript（strict mode）+ Tailwind CSS + Recharts + Zustand + axios + React Router v6。UI 元件以自刻為主，必要時引入 shadcn/ui。詳見架構書 §3.2。

### 常用指令備忘（T3.1 完成後生效）

```bash
npm install              # 安裝依賴
npm run dev              # 開發伺服器
npm run build            # 產出正式版
npm run preview          # 預覽 build 結果
npm run lint             # ESLint
npm run typecheck        # tsc --noEmit
```

---

## 開發守則

1. **註解語言**：繁體中文。
2. **變數命名**：英文，camelCase（變數）/ PascalCase（元件、類別）。
3. **TypeScript strict mode 必開**：不允許 `any`，未知型別用 `unknown`。
4. **不在前端硬編碼 API URL**：一律走 `src/api/client.ts`（CLAUDE.md §4）。
5. **不寫 `console.log` 進 commit**：開發時用 dev-only logger。
6. **狀態管理**：用 Zustand，不引入 Redux。
7. **HTTP**：用 axios，不直接用 `fetch`。
8. **RWD**：手機優先，斷點 sm 640 / md 768 / lg 1024。Dashboard 卡片：手機 1 卡 / 平板 2 卡 / 桌機 3 卡（架構書 §9.5）。
9. **commit 前**：`npm run lint` + `npm run typecheck` 必須通過。

---

## 任務追蹤

當前任務見 `ARCHITECTURE.md` §10。每完成一個 task 就停下等 review，**禁止連續執行多個 task**（CLAUDE.md §2）。
