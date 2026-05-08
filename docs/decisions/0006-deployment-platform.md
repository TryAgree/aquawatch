# ADR-0006: Deployment platform — Render (backend) + Vercel (frontend)

- **狀態**：Accepted
- **日期**：2026-05-09
- **決策者**：阿恩
- **參考**：
  - `render.yaml`（IaC blueprint）
  - `frontend/vercel.json`（SPA rewrites）
  - `backend/requirements.prod.txt`（uv export 後 commit）
  - 阿恩 T6.4 prompt 與裁示

---

## 背景（Context）

T6.4 把專案從 localhost 推上公開 URL，作為求職 demo 與 Phase 4+ 的部署 baseline。
不做付費資源、不做 CI/CD 自動部署、不做 staging environment（YAGNI）。

需要解決：
1. backend 如何 host 一個 FastAPI app（含 lifespan + SQLite + simulator path dep）
2. frontend 如何 host 一個 Vite SPA（含 SPA fallback）
3. 跨服務 CORS 串接
4. demo data 在 production 如何自動就位
5. 真實截圖如何取代 SVG placeholder

---

## 決策（Decision）

### D1=A：Backend 部署到 Render Web Service free tier
- 設定門檻最低（單一 `render.yaml` blueprint）
- Python runtime 自動偵測
- 自帶 https + 健康檢查
- Trade-off：閒置 15 分鐘 sleep（cold start ~30s）+ 無 persistent disk

### D2=A：Frontend 部署到 Vercel free tier
- Vite framework preset 完整
- SPA rewrites 由 `vercel.json` 一行處理
- 環境變數 dashboard UI 直觀
- 自帶 https + CDN

### D3=A：SQLite + Render free tier（接受 cold-start reset）
- Render free 無 persistent disk → SQLite db 在重啟時被重置
- **不**改 PostgreSQL（90 天 free 到期需重建、額外 dep `asyncpg`、增加 alembic 跑 migration 的部署複雜度）
- 由 D4=A lifespan auto-seed 緩解：每次啟動偵測無 ponds 就重建

### D4=A：lifespan auto-seed if `pond_count == 0`
- 冪等：`Base.metadata.create_all` + `SELECT COUNT FROM ponds` 守備
- 取代 alembic 在 production 跑 migration 的複雜度
- guard `app_env == "prod"` 避免 dev 模式干擾既有 db
- log 記錄 seeded 結果方便 Render logs debug

### D5=C：維持靜態 coverage 徽章
- T6.4 範圍排除 CI/CD 設定（YAGNI）
- 後續 task 視需要評估 codecov / shields.io

### D6=A：CORSMiddleware 立即加進 backend
- 既有 `app/main.py` 沒有 CORSMiddleware（dev 模式 frontend 5173 → backend 8000 在 browser 應有 CORS 風險，僅 curl 測試掩蓋了問題）
- Settings 加 `cors_allow_origins` env var（預設含 5173 + 3000）+ helper property `cors_allow_origins_list` 處理逗號分隔
- 4 個 settings tests 守備邊界（trailing comma / whitespace / single origin / default）

### D7=A：SQLite cold-start reset 包裝為 feature
- README「Demo 資料說明」段落明確 framing：
  > 本 demo 每 15 分鐘無流量會 sleep，重新喚醒時恢復初始展示狀態（A/B/C 三池 + 警報 baseline）。
  > **這是刻意設計**：每位訪客看到一致的展示樣貌。
- 不視為 bug，而是「demo 一致性」設計選擇
- 真實生產環境（付費 disk / PostgreSQL）才需持久化，當前 demo 階段不需要

---

## 後果（Consequences）

### 正向
- 兩個免費服務串成的全套線上 demo
- README Live Demo URL 可直接分享
- CORS 從原本未處理升級為跨環境守備
- lifespan auto-seed 抹平 Render free 限制

### 反向 / 限制
- 第一次請求慢（cold start ~30s）→ README banner 提示
- 使用者操作（resolve alert 等）在 cold start 後丟失 → 接受為 demo 一致性 feature
- requirements.prod.txt 須在新增依賴時手動重新匯出（commit `uv export` 結果）
- simulator path dep 在 build 時用 `pip install ../simulator` 顯式安裝

### 部署架構

```
┌──────────────────┐         ┌─────────────────────┐
│   Vercel CDN     │ ──CORS─→│  Render Web Service │
│   (Vite SPA)     │ ←─JSON──│  (FastAPI + SQLite) │
│   .vercel.app    │         │   .onrender.com     │
└──────────────────┘         └─────────────────────┘
        ↑                              ↑
        │ VITE_API_BASE_URL            │ CORS_ALLOW_ORIGINS
        │ (Vercel env var)             │ (Render env var)
        └────────── 互填彼此 URL ─────┘
```

---

## Refs

- `render.yaml` — IaC blueprint
- `frontend/vercel.json` — SPA fallback rewrites
- `backend/requirements.prod.txt` — uv export（commit）
- `backend/app/main.py` — CORSMiddleware + lifespan auto-seed
- `backend/app/config.py` — Settings + cors_allow_origins_list helper
- `backend/tests/test_config.py` — 4 settings tests
- README §Live Demo + §Deployment
