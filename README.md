# AquaWatch — 水產養殖場智慧監控系統

![python](https://img.shields.io/badge/python-3.11+-blue)
![fastapi](https://img.shields.io/badge/fastapi-0.110+-green)
![coverage](backend/badges/coverage.svg)
![tests](https://img.shields.io/badge/tests-233%20passing-success)
![phase](https://img.shields.io/badge/phase-3%20complete-success)

> 為小型家庭式養殖戶設計的水質監控、病害早期預警與日誌報表系統。

---

## 🌊 Live Demo

**[https://aquawatch-frontend.vercel.app](https://aquawatch-frontend.vercel.app)** ← TODO(T6.4-handoff): 替換真實 URL

> ⚠️ **首次載入需等 30 秒**：後端 Render free tier 在閒置 15 分鐘後 sleep，cold start 約 30s 才回應第一個請求。
>
> 💡 **Demo 資料說明**：本 demo 每 15 分鐘無流量會 sleep，重新喚醒時恢復初始展示狀態（A/B/C 三池 + 警報 baseline）。**這是刻意設計**：每位訪客都看到一致的展示樣貌。如需測試「resolve alert 後 bell badge 數字 -1」等狀態變化，請在同一 session 內完成。

---

## 一句話描述

整合 IoT 模擬器、FastAPI 後端、React 儀表板與規則引擎風險評分，協助養殖戶在凌晨缺氧或病害爆發前提早處置。

---

## Screenshots

> T3.5 commit 為 placeholder SVG（`frontend/screenshots/`）；正式截圖規格與補圖流程見 [`frontend/screenshots/README.md`](frontend/screenshots/README.md)。

| Dashboard | PondDetail |
|-----------|------------|
| ![dashboard](frontend/screenshots/01-dashboard.svg) | ![pond detail](frontend/screenshots/02-pond-detail.svg) |

| Alerts | Design System |
|--------|---------------|
| ![alerts](frontend/screenshots/03-alerts-list.svg) | ![design system](frontend/screenshots/04-design-system.svg) |

---

## Quick Start

```bash
# 1. Clone + 安裝依賴
git clone <repo-url> aquawatch
cd aquawatch/backend
uv sync                              # 安裝 backend + simulator (path dep)
cp .env.example .env

# 2. 重置 + 灌 demo 資料（1 user + 3 ponds + 2736 readings）
uv run python -m app.reset_db

# 3. 啟動 API server（保持這個視窗開著）
uv run uvicorn app.main:app --port 8000
# Swagger UI: http://localhost:8000/docs

# 4. 另開一個 terminal 跑模擬器（缺氧 demo 情境）
cd aquawatch/backend
uv run aquawatch-simulator --pond-id 1 --interval-seconds 5 \
    --duration-seconds 60 --profile low_oxygen \
    --output http --http-url http://localhost:8000

# 5. 觀察結果
#    GET http://localhost:8000/api/v1/ponds/1/latest   → status.level=critical
#    GET http://localhost:8000/api/v1/alerts           → 中文警報訊息
```

跑測試 / 看覆蓋率：

```bash
cd backend
uv run pytest                                          # 跑全部 152 測試
uv run pytest --cov=app --cov=simulator --cov-report=term-missing
```

---

## Features

> 隨各 Phase 完成同步更新。

- [ ] 多池即時水質監控（DO、pH、溫度）
- [ ] 警報引擎（即時門檻 + 預測外推）
- [ ] 病害風險評分（規則引擎，含文獻引用）
- [ ] LINE Notify 警報推播
- [ ] 每日報表 PDF 匯出

---

## 技術棧

後端 FastAPI + SQLAlchemy + SQLite + Pydantic v2 + scikit-learn・前端 React 18 + Vite + TypeScript + Tailwind CSS + Recharts + Zustand・模擬器 Python CLI・套件管理 uv（Python） / npm（Node）。詳見 [`ARCHITECTURE.md`](ARCHITECTURE.md) §3。

---

## 設計決策

所有架構層級的決策記錄於 [`docs/decisions/`](docs/decisions/)（ADR）。

- [ADR-0001: Record architecture decisions](docs/decisions/0001-record-architecture-decisions.md)
- [ADR-0002: src layout for Python packages](docs/decisions/0002-src-layout-for-python-packages.md)

---

## Demo 資料說明

執行 `cd backend && uv run python -m app.reset_db` 後，DB 會被灌入 1 個使用者（`username="demo"`）與 3 個養殖池，故意採用不同物種、不同放苗天數，以呈現「多池對比」與「業務語意正確」的設計：

| 池子 | 物種 | 放苗天數 | Readings 範圍 | 鹽度 | 備註 |
|------|------|----------|---------------|------|------|
| A 池 | 白蝦（white_shrimp） | 60 天前放苗 | 過去 **7 天** | 18 ppt（半鹹水） | 高密度蝦塭（80 尾/m³），耗氧明顯 |
| B 池 | 吳郭魚（tilapia） | 30 天前放苗 | 過去 **7 天** | None（淡水） | 廣溫耐缺氧，DO 中心略高 |
| C 池 | 金目鱸（sea_bass） | 5 天前放苗 | 過去 **5 天** | 25 ppt（海水） | **僅 5 天**：放苗前不可能有讀數，故 readings 跟隨 `stocked_at` 截短 |

**為什麼 C 池只有 5 天？**

業務語意正確優先於資料量整齊。C 池剛放苗 5 天，灌 7 天 readings 等於「在魚還沒放進池子前就有水質紀錄」，不合理。三個池的時間軸彼此獨立，正反映真實養殖場「不同池子處於不同生產週期」的常態。

所有 readings 的 `source` 欄位都是 `simulator`，與未來真實感測器資料 (`sensor`) 在 schema 上可區分（架構書 §5.2）。日週期使用物理模型而非 `random()`：DO/溫度/pH 高峰落在當地 15:00、低點 03:00–05:00（藻類光合作用 + 水體熱慣性），詳見 [`simulator/src/simulator/profiles.py`](simulator/src/simulator/profiles.py)。

**剛跑完 `reset_db` 時的觀察視窗行為**：`/api/v1/ponds/{id}/latest` 回應的 `status.do_trend` 與 `status.predicted_do_30min` 可能為 `null`，因為這兩者需要「最後一筆 measured_at 往前 30 分鐘」內有歷史樣本。Seed 資料的 `measured_at` 對齊到 reset 執行時的「現在」往回推，但靜止狀態下沒有新讀數進來。等 simulator 跑 30+ 分鐘累積即時資料後即會恢復。**這不是 bug，是業務語意正確的反映**。

---

## Deployment

線上部署架構（T6.4，[ADR-0006](docs/decisions/0006-deployment-platform.md)）：

```
┌──────────────────┐         ┌─────────────────────┐
│   Vercel CDN     │ ──CORS─→│  Render Web Service │
│   (Vite SPA)     │ ←─JSON──│  (FastAPI + SQLite) │
│   .vercel.app    │         │   .onrender.com     │
└──────────────────┘         └─────────────────────┘
```

兩個免費平台 + zero-downtime auto-seed。詳細裁示見 ADR-0006。

### Step 1: 部署 Backend 到 Render

1. push 此 repo 到 GitHub（如尚未）
2. 登入 [Render Dashboard](https://dashboard.render.com) → **New** → **Blueprint**
3. 選擇此 repo → Render 自動讀取 `render.yaml`
4. 等 build（~3-5 分鐘）+ first deploy
5. 取得 backend URL（例：`https://aquawatch-backend-xxxx.onrender.com`）
6. **驗證**：
   ```bash
   curl https://aquawatch-backend-xxxx.onrender.com/api/v1/health
   # 期待：{"status":"ok","version":"0.1.0","timestamp":"2026-..."}

   curl https://aquawatch-backend-xxxx.onrender.com/api/v1/ponds
   # 期待：3 個池的 JSON array（auto-seed 已跑）
   ```

### Step 2: 部署 Frontend 到 Vercel

1. 登入 [Vercel Dashboard](https://vercel.com/dashboard) → **Add New** → **Project**
2. Import 同一 GitHub repo
3. Configure Project：
   - **Root Directory**: `frontend`
   - **Framework Preset**: Vite（自動偵測 `vercel.json`）
   - **Environment Variables**:
     - `VITE_API_BASE_URL` = `https://aquawatch-backend-xxxx.onrender.com/api/v1`（Step 1 取得的 URL）
4. Deploy → 等 build（~1-2 分鐘）
5. 取得 frontend URL（例：`https://aquawatch-frontend.vercel.app`）
6. **驗證**：
   ```bash
   # SPA fallback 確認（直接訪問 deep link 不會 404）
   curl -I https://aquawatch-frontend.vercel.app/pond/1
   # 期待：HTTP/2 200（Vercel 走 rewrites 回 index.html）
   ```

### Step 3: 串接 CORS（互填 URL）

1. 回 Render Dashboard → 此 service → **Environment** → 編輯：
   - `CORS_ALLOW_ORIGINS` = `https://aquawatch-frontend.vercel.app`（Step 2 取得的 URL）
2. Manual Deploy 或等自動重啟（~30s）
3. **驗證**：
   ```bash
   # CORS preflight check
   curl -i -X OPTIONS https://aquawatch-backend-xxxx.onrender.com/api/v1/ponds \
     -H "Origin: https://aquawatch-frontend.vercel.app" \
     -H "Access-Control-Request-Method: GET"
   # 期待：access-control-allow-origin: https://aquawatch-frontend.vercel.app
   ```
4. 打開 `https://aquawatch-frontend.vercel.app` → 三池資料應正常載入（DevTools Network 無 CORS 錯誤）

### 環境變數總表

| Service | Key | 範例 / 說明 |
|---------|-----|-------------|
| Render | `APP_ENV` | `prod`（render.yaml 已設） |
| Render | `LOG_LEVEL` | `INFO`（render.yaml 已設） |
| Render | `PYTHONIOENCODING` | `utf-8`（render.yaml 已設，中文 logger 不亂碼） |
| Render | `DATABASE_URL` | `sqlite+aiosqlite:///./aquawatch.db`（render.yaml 已設） |
| Render | `CORS_ALLOW_ORIGINS` | **手動填**：`https://<vercel-url>` |
| Vercel | `VITE_API_BASE_URL` | **手動填**：`https://<render-url>/api/v1` |

### 重新匯出 backend 依賴（新增 dep 後必跑）

```bash
cd backend
uv export --no-dev --no-emit-project --no-hashes 2>/dev/null \
  | grep -v "^-e \.\./simulator" \
  | grep -v "^    # via aquawatch-backend$" > requirements.prod.txt
git commit -am "chore(deploy): refresh requirements.prod.txt"
```

> 📷 部署完截圖：依 [`frontend/screenshots/README.md`](frontend/screenshots/README.md) 流程拍 4 張 production PNG 取代 SVG placeholder，並把主 README 圖片副檔名從 `.svg` 改 `.png`。

---

## Changelog

> `README.md` Changelog 段為 **`[ARCH]` 修訂索引**，幫助快速 grep 架構異動歷史。
> 詳細人類可讀版本紀錄見 [`CHANGELOG.md`](CHANGELOG.md)（Keep a Changelog 格式）。

格式：`[type] YYYY-MM-DD — 說明`。`[ARCH]` 代表異動 `ARCHITECTURE.md`。

- `[ARCH]` 2026-05-07 — §13 變更管理章節新增 `CHANGELOG.md` 與 README Changelog 段並存的職責分離說明。
- `[ARCH]` 2026-05-07 — §5.2 alert.category 列舉重定義（原 `do_low` 拆為 `do_critical` / `do_warning` / `do_predicted`，新增 `temp_low`）；§6.2 `/alerts` 加 `?since=<ISO8601>` 參數；§7.1 補完 do_warning 持續判定（連續且 ≥ 3 筆樣本）；§7.2 補 critical 穿透去抖動的設計依據（架構書 §1 痛點 #1）。
- `[ARCH]` 2026-05-07 — §6.2 新增 `POST /ponds/{id}/readings/batch`（最多 1000 筆/次，atomic）；補完 `?range&limit` 描述。
- `[ARCH]` 2026-05-06 — §4 simulator 改為 src layout（`simulator/src/simulator/{__init__.py, profiles.py, main.py}`），並把原 `simulator.py` 改名 `main.py` 解決 flat layout 下 package/module 同名衝突。透過 uv path dependency 讓 backend 可 import。
- `[ARCH]` 2026-05-06 — §5.2 標註所有 enum 欄位的鎖定列舉值（`pond.species` / `pond.status` / `reading.source` / `alert.level` / `alert.category`）。⚠️ 已記錄 §7.1 警報規則 `temp_low` 與 §5.2 `alert.category` 列舉的歧異，待 T2.4 處理。
- `[ARCH]` 2026-05-06 — 修訂目錄結構（移除外層 `aquawatch/` 包裝）與套件管理工具（鎖定 uv，不維護 `requirements.txt`）；Phase 5/6 部分項目標為「拿到面試後執行」，T6.4 部署提前至 W3 末。
- `[chore]` 2026-05-06 — Initial project skeleton（T1.1 完成）。
