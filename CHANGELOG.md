# Changelog

All notable changes to the AquaWatch project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Version numbering uses **hybrid task-id**: `0.<phase>.<task>` (e.g. `0.1.3` = Phase 1, T1.3; `0.2.4` = Phase 2, T2.4). Internal versions, not published to PyPI.

---

## [Unreleased] — Phase 3 進行中（T3.2+）

---

## [0.2.6.1] — 2026-05-08 — T2.6.1 Backend datetime tz-suffix consistency hot-fix

### Fixed
- **Backend datetime fields now consistently include timezone suffix** (`+00:00` / `Z`)
  - 之前 `PondRead.created_at` / `AlertRead.triggered_at,resolved_at` / `UserRead.created_at` 沒套 `ReadDatetime` validator，DB 回讀 SQLite 不附 tzinfo，導致前端拿到的 ISO string 時區行為與 `reading.measured_at` 不一致
  - 觸發背景：T3.2 Live curl 驗證時 frontend agent 抓到 contract drift

### Changed (`[ARCH]`)
- 新增 `app/schemas/_common.py`：把 `AwareDatetime` / `ReadDatetime` 從 `reading.py` 升級為跨 schema 共用
- `app/schemas/{pond,alert,user,latest,reading}.py` 統一改 import from `_common`
- `reading.py` re-export `AwareDatetime` / `ReadDatetime` 維持 backward compat（既有 import 路徑不破）

### Tests
- `tests/api/test_datetime_consistency.py`：6 個 contract 測試守備所有 GET endpoint 的 datetime 欄位都有 tz 後綴（regex `[+-]\d{2}:\d{2}|Z$`）
  - pond.created_at（list + detail）
  - alert.triggered_at（open list）+ resolved_at（resolved list）
  - latest.measured_at（reading 種子後）
  - reading.measured_at（回歸守備）
- 後端測試 152 → 158 passed（+6），coverage 98.8%（觸及檔案皆 100%）

---

## [0.3.1] — 2026-05-07 — T3.1 Frontend init with design tokens

### Added
- **Vite 8 + React 19 + TypeScript 6 strict mode** 初始化（`frontend/`），用 `pnpm create vite`
- **Tailwind CSS v3** + 自訂設計 tokens（D2=B 阿恩推翻 v4）
  - `src/styles/tokens.css`：16 個 CSS 變數（bg/border/text/accent/status/chart）— **single source of truth**
  - `tailwind.config.js`：colors 全走 `var(--xxx)`，改色只動 tokens.css 一處
  - 自訂 `animate-alert-pulse` keyframes（光暈擴散，2s cubic-bezier；非 Tailwind 內建淡入淡出）
- **字型**：Inter 400/500/600/700 + JetBrains Mono 400/500（@fontsource 本地引入，不依賴 CDN）
- **自刻基礎元件**（`src/components/ui/`）：
  - `Card`：bg-elevated + border-subtle + rounded-lg + p-6
  - `Button`：primary（青綠 accent）/ ghost（border only）兩 variant + 200ms transition
  - `StatusDot`：normal/warning/critical 三色，critical+pulse 套 alert-pulse 光暈
  - `cn()` helper：最簡 filter+join 版（TODO(T3.3): 引入 shadcn 時改 clsx + tailwind-merge）
- **App.tsx 設計系統 showcase**：
  - 三張 PondCard mockup 對應 T3.3 真實樣貌（normal / warning / critical）
  - Color tokens swatches（5 組）/ Button cases / Typography sample / footer metadata
- **Tests**：Vitest 4 + Testing Library + jsdom + 2 smoke test 檔（6 tests passing）
- **ESLint flat config**（D4=A strictTypeChecked + stylisticTypeChecked + Prettier）+ Prettier 3
- **`frontend/MODULE.md`** 5 大段：配色 token 準則 / 自刻 vs shadcn 邊界 / 動效原則 / 排版規格 / API 慣例

### Changed (`[ARCH]`)
- `.gitignore` 的 `lib/` → `/lib/`（Python distutils 用，不誤殺 frontend/src/lib/）
- ADR-0003：T3.1 frontend init supersedes T1.1 skeleton（備份 12 個占位檔內容後刪除）

### Documentation
- `CLAUDE.md` §8 推到 T3.2

---

---

## [0.2.5] — 2026-05-07 — T2.5 Test coverage and Phase 2 wrap-up

### Added
- **pytest-cov + coverage tooling**：`[tool.coverage]` 設定、`source=[app, simulator]`、HTML/XML 報告、`exclude_lines` 規則
- **3 個契約測試**：
  - `test_create_reading_atomic_on_db_error`（單筆 IntegrityError 對稱版）
  - `test_cli_low_oxygen_runs_to_completion`（守 T2.4.5 契約：DO 起始>結束+2、結束<4、12±2 筆）
  - `test_envelope_for_generic_http_exception`（守 envelope handler `detail` 非 dict 路徑）
- **4 個 cascade integration 測試**（`tests/integration/test_cascade.py`）：
  - 刪 pond 三層 cascade
  - 刪 user 四層 cascade
  - 多 user 隔離（刪 alice 不影響 bob）
  - 占位 `xfail`：未來 admin DELETE 須加 demo user 保護
- **5 個 edge case 測試**：
  - 同 measured_at 的 batch 仍 atomic
  - `?range=7d` 但只有 24h 資料
  - 池無 readings 但仍可有 alerts
  - `?since=未來時間` 回 200 + []
  - `reset_db` 重複跑（idempotent）
  - latest.warnings 在 alert resolve 後即時消失
- **Coverage 徽章**：`backend/badges/coverage.svg` 由 genbadge 本地產生
- **CHANGELOG.md**：本檔；Keep a Changelog 格式

### Changed
- `app/api/readings.py`：`HTTP_422_UNPROCESSABLE_ENTITY` → `HTTP_422_UNPROCESSABLE_CONTENT`（消除 starlette 1.0 deprecation warning）
- `README.md`：Quick Start 完整化（git clone → uv sync → reset_db → uvicorn → simulator）+ 5 個徽章（python / fastapi / coverage / tests / phase）
- `backend/MODULE.md`：新增「測試覆蓋率原則」章節（不追求 100%）+ Windows 踩雷紀錄第 4 條（genbadge cp950 需 PYTHONUTF8=1）
- `docs/api-spec.md`：補上目錄（TOC）

### Fixed
- 修 starlette 1.0 deprecation warning（`UNPROCESSABLE_ENTITY` → `UNPROCESSABLE_CONTENT`）

### Coverage
- 整體：**99.2%**（885 stmts / 118 branches，0 missing branch）
- services/ + api/：100%
- models/ + schemas/：100%
- boilerplate（main.py lifespan）：84.6%

---

## [0.2.4.5] — 2026-05-07 — T2.4.5 Low oxygen profile

### Added
- `simulator/profiles.py::generate_low_oxygen_readings(start, end, interval, ...)` 缺氧情境
  - DO 從 6.0 線性下降至 2.5；pH/temp 維持正常 ± noise
  - demo 拍片用：60 秒展示 do_warning + do_critical 連環觸發
- `simulator/main.py::_run_low_oxygen` async helper：batch generator + 真實時鐘 sleep
- 7 個測試（5 profile 純函式 + 2 CLI 守備）

### Changed
- `simulator/main.py`：移除 `--profile=low_oxygen` 的 NotImplementedError；disease 仍 raise
- `_validate_args`：`low_oxygen` 必須帶 `--duration-seconds`

---

## [0.2.4] — 2026-05-07 — T2.4 Alert engine

### Added
- `app/services/alert_engine.py`：純函式警報引擎（6 規則）
  - `do_critical`（穿透去抖動）/ `do_warning`（連續 10min + ≥ 3 樣本）/ `do_predicted` / `ph_abnormal` / `temp_high` / `temp_low`
  - `AlertCandidate` / `ReadingSnapshot` 純資料 dataclass
  - 中文訊息對應水產學課程 + 業界 SOP
- `app/api/alerts.py`：`GET /alerts?status=&level=&pond_id=&since=` + `POST /alerts/{id}/resolve`（idempotent）
- `app/api/readings.py`：POST single + batch 寫入時同 transaction 觸發警報引擎（atomic）
- `app/api/status.py`：`/latest` 整合 alerts table（level=max(open) + warnings list）
- `docs/alert-rules.md`：規則表 + 訊息範本
- 31 個新測試（15 alert_engine + 11 alerts API + 3 readings 整合 + 2 latest 整合）

### Changed (BREAKING — `[ARCH]`)
- `alert.category` enum 重定義：原 `do_low` 拆為 `do_critical` / `do_warning` / `do_predicted`，新增 `temp_low`
- `GET /alerts` 加 `?since=<ISO8601>` 參數（前端輪詢取增量）
- §7.1 補完 `do_warning` 連續判定（≥ 3 筆樣本）
- §7.2 補 critical 穿透去抖動的設計依據

---

## [0.2.3] — 2026-05-07 — T2.3 Latest endpoint with DO prediction

### Added
- `app/services/predictor.py`：純函式 service 層起手
  - `predict_do_30min`：純 Python least squares 線性回歸，外推「最後 measured_at + 30min」
  - `compute_do_trend`：差距 > 0.3 mg/L 標 rising/falling，cutoff 以資料端時間錨點
  - `compute_status_level`：DO 門檻判定，自我守備 None 輸入
- `app/api/status.py` + `LatestResponse` schema：`GET /ponds/{id}/latest`
  - 嚴守架構書 §6.3 結構（`pond_id` / `measured_at` / `metrics` / `status`）
  - 無 readings 時回 200 + 全 null（不 404，業務語意明確區分）
- 20 個測試（14 predictor 純函式 + 6 latest API）
- `backend/MODULE.md` 加「Service 層約定」章節

---

## [0.2.2] — 2026-05-06 — T2.2 Readings endpoints

### Added
- `app/api/readings.py`：3 個 endpoint
  - `GET /ponds/{id}/readings?range=1h|24h|7d&limit=N`：升序，limit 取最近 N 筆（subquery DESC→ASC）
  - `POST /ponds/{id}/readings`：單筆，extra='forbid' 攔 pond_id 偽造
  - `POST /ponds/{id}/readings/batch`：1-1000 筆，atomic（IntegrityError → rollback + 422 BATCH_INTEGRITY_ERROR）
- `tz-aware datetime` 守備：input strict，output 補 UTC（SQLite 行為相容）
- 19 個測試含 EXPLAIN QUERY PLAN 守護 `ix_readings_pond_measured` 索引被優化器採用

### Changed (`[ARCH]`)
- §6.2 加 `POST /readings/batch` 條目

---

## [0.2.1] — 2026-05-06 — T2.1 Ponds CRUD with envelope

### Added
- `app/api/ponds.py`：4 個 endpoint（list / detail / create / patch）
- `app/api/deps.py::get_current_user`：寫死 demo user，503 訊息含可複製貼上的修復指令
- 全域 exception handlers：`{"error": {"code", "message"}}` 統一格式
- IDOR 防線：他人 pond 一律 404（不 403，避免存在性洩漏；OWASP API #1 對策）
- 14 個測試含 IDOR 守備 + envelope 守護 + user_id 偽造攔截

---

## [0.1.5] — 2026-05-06 — T1.5 Simulator CLI

### Added
- `simulator/src/simulator/{streaming,sinks,main}.py`：3 個 sink ABC + Stdout/File/Http 實作 + CLI
  - 時鐘漂移修正（絕對時間錨點）
  - FileSink LF newline（跨平台）
  - HttpSink 連續失敗閾值警告（不 raise）
  - `_json_default` naive datetime 強制 raise
- `aquawatch-simulator` entry point
- 32 個測試（profiles 7 + streaming 6 + sinks 10 + main 9）
- ADR-0002：src layout for Python packages（解 hatch editable + flat layout 衝突）

---

## [0.1.4] — 2026-05-06 — T1.4 Seed and reset scripts

### Added
- `app/seed_db.py` + `SeedResult`：1 user + 3 ponds（A 白蝦 60d / B 吳郭魚 30d / C 金目鱸 5d）+ 2736 readings
- `app/reset_db.py`：`drop+init+seed` 一條龍，`--no-seed` flag，prod 防呆
- `simulator/src/simulator/profiles.py::generate_normal_readings`：日週期物理模型（cosine + 物種偏移 + 確定性 noise）
- 10 個測試（含區間平均 diurnal 守護）

---

## [0.1.3] — 2026-05-06 — T1.3 ORM models and Pydantic schemas

### Added
- 5 ORM models（User / Pond / Reading / Alert / DailyReport）+ 6 enums（StrEnum + SAEnum native_enum=False）
- 5 Pydantic schemas × 3 變體（Base / Create / Read）
- Alembic 骨架（async env.py）
- `app/database.py`：SQLite PRAGMA foreign_keys=ON event listener
- 6 個 model 測試含 cascade 守備
- `backend/MODULE.md` 加 Async Query Conventions（`lazy="raise_on_sql"` 金科玉律）

### Changed (`[ARCH]`)
- §5.2 標註所有 enum 欄位的鎖定列舉值

---

## [0.1.2] — 2026-05-06 — T1.2 FastAPI skeleton

### Added
- FastAPI app + `GET /api/v1/health`
- `app/config.py` Pydantic Settings + `.env.example`
- `app/database.py` async SQLAlchemy 2.0 + aiosqlite
- 3 個 health 測試
- `.gitattributes`：行尾鎖定 LF（`.bat`/`.cmd`/`.ps1` 保留 CRLF）

---

## [0.1.1] — 2026-05-06 — T1.1 Initial skeleton

### Added
- 目錄結構（`backend/` + `frontend/` + `simulator/` + `docs/`）
- `ARCHITECTURE.md`、`CLAUDE.md`、各層 `MODULE.md` 骨架
- ADR-0001：Record architecture decisions（採 [Architecture Decision Records](https://adr.github.io/) 機制）
- `.gitignore`、`.editorconfig`、`pyproject.toml`（uv 鎖定）
- Git init on `main` branch

### Changed (`[ARCH]`)
- §3.1 套件管理鎖定 `uv`
- §4 目錄樹移除外層 `aquawatch/` 包裝
- §10 Phase 5/6 部分標為「拿到面試後執行」
