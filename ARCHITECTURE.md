# 水產養殖場智慧監控系統 — 架構書 (For Claude Code)

> **文件性質**：本文件是 Claude Code 的工作藍圖。所有命名、目錄結構、技術選型、API 規格、開發順序都以此為準。Claude Code 在每次工作前必須先讀此文件，產生變更時必須同步更新。
>
> **作者**：阿恩（高科養殖一甲）
> **目標**：建立可作為作品集的智慧水產監控系統 Demo，向公司展示「養殖領域知識 + 全端技術整合」的能力。

---

## 0. Claude Code 工作守則

1. **先讀後寫**：開工前讀完本文件 + `README.md` + 當前模組的 `MODULE.md`。
2. **小步提交**：每完成一個 task（見 §10）就停下來，等待人工確認再繼續。
3. **拒絕擴張**：不在本文件範圍外新增功能、套件、檔案。要新增請先更新本架構書。
4. **註解語言**：程式碼註解一律使用**繁體中文**，變數命名使用英文。
5. **測試優先**：每個後端模組至少要有對應的 pytest 檔案。
6. **誠實標註**：模擬數據、假資料、未訓練模型都必須在程式碼與 UI 上明確標註 `[MOCK]` 或 `[DEMO]`。
7. **避免過度工程**：能用 SQLite 就不要 PostgreSQL，能用規則引擎就不要深度學習。

---

## 1. 產品定位

| 項目 | 內容 |
|------|------|
| **產品名稱** | AquaWatch（暫定） |
| **目標用戶** | 小型家庭式養殖戶（1–10 池），以台灣南部蝦類/魚類混養為主要場景 |
| **核心痛點** | (1) 凌晨缺氧暴斃 (2) 病害（WSSV/EHP/NNV）發現太晚 (3) 缺乏可給合作社/買家看的養殖紀錄 |
| **差異化** | (1) AI 病害早期預警（規則引擎 + 異常偵測）(2) 養殖戶語言的中文介面 (3) LINE 警報推播 (4) 自動化日誌報表 |
| **非目標** | 不做大型工業級養殖場、不做飼料自動投放、不做設備控制（只監控不控制） |

---

## 2. 系統總覽

```
┌─────────────────┐    MQTT/HTTP     ┌──────────────┐    Query    ┌─────────────┐
│  感測器層        │ ───────────────▶ │  後端 API     │ ◀────────── │  前端儀表板  │
│ (Simulator/ESP) │                  │  (FastAPI)   │             │ (React+Vite)│
└─────────────────┘                  └──────┬───────┘             └─────────────┘
                                            │
                              ┌─────────────┼─────────────┐
                              ▼             ▼             ▼
                       ┌──────────┐  ┌──────────┐  ┌──────────────┐
                       │ SQLite   │  │ AI 模組   │  │ LINE Notify  │
                       │ (時序+   │  │ 異常偵測  │  │  警報推播     │
                       │  業務)   │  │ +病害評分 │  │              │
                       └──────────┘  └──────────┘  └──────────────┘
```

**設計原則**：
- 感測器層與後端解耦，模擬器與真實硬體共用同一份 API contract。
- 前端不直接連資料庫，所有資料經 FastAPI。
- AI 模組為獨立 service，可關閉或替換，不影響主系統運作。

---

## 3. 技術棧（鎖定，不得擅自更換）

### 3.1 後端
- **語言**：Python 3.11+
- **框架**：FastAPI 0.110+
- **ORM**：SQLAlchemy 2.0（async）
- **資料庫**：SQLite（開發 + Demo），架構需可平滑遷移至 PostgreSQL/InfluxDB
- **資料驗證**：Pydantic v2
- **AI/ML**：scikit-learn（Isolation Forest）、numpy、pandas
- **任務排程**：APScheduler（產生模擬資料、產出每日報表）
- **測試**：pytest、httpx
- **套件管理**：uv（鎖定）。產出 `pyproject.toml` 與 `uv.lock`，不維護 `requirements.txt`。

### 3.2 前端
- **框架**：React 18 + Vite
- **語言**：TypeScript
- **樣式**：Tailwind CSS
- **圖表**：Recharts
- **狀態管理**：Zustand（輕量，不用 Redux）
- **HTTP**：axios
- **路由**：React Router v6
- **UI 元件**：自刻為主，必要時用 shadcn/ui

### 3.3 模擬器
- **語言**：Python 3.11+
- **方式**：可獨立執行的 CLI 程式，定時透過 HTTP POST 將資料推送至後端

### 3.4 部署（Demo 階段）
- **後端**：本地或 Render 免費方案
- **前端**：Vercel / Cloudflare Pages
- **資料庫**：SQLite 檔案隨後端部署

---

## 4. 目錄結構（必須遵守）

```
養殖專案/                        # 專案根目錄（無外層 aquawatch/ 包裝）
├── ARCHITECTURE.md              # 本文件（最高指導原則）
├── README.md                    # 給人看的專案介紹
├── CLAUDE.md                    # Claude Code 入口（指向本文件）
├── .editorconfig                # 跨編輯器一致性
├── .gitignore
├── docker-compose.yml           # 一鍵啟動（後期）
│
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口
│   │   ├── config.py            # 環境變數
│   │   ├── database.py          # DB 連線
│   │   ├── models/              # SQLAlchemy ORM
│   │   │   ├── pond.py
│   │   │   ├── reading.py
│   │   │   ├── alert.py
│   │   │   └── user.py
│   │   ├── schemas/             # Pydantic
│   │   ├── api/                 # 路由
│   │   │   ├── ponds.py
│   │   │   ├── readings.py
│   │   │   ├── alerts.py
│   │   │   └── reports.py
│   │   ├── services/            # 業務邏輯
│   │   │   ├── alert_engine.py
│   │   │   ├── disease_risk.py
│   │   │   ├── anomaly_detector.py
│   │   │   └── line_notifier.py
│   │   └── utils/
│   ├── tests/
│   ├── pyproject.toml           # uv 管理，T1.2 建立
│   └── MODULE.md                # 後端開發守則
│
├── frontend/
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx    # 多池總覽
│   │   │   ├── PondDetail.tsx   # 單池詳情
│   │   │   ├── Alerts.tsx       # 警報中心
│   │   │   └── Reports.tsx      # 日誌報表
│   │   ├── components/
│   │   │   ├── PondCard.tsx
│   │   │   ├── MetricChart.tsx
│   │   │   ├── AlertBadge.tsx
│   │   │   └── RiskGauge.tsx
│   │   ├── stores/              # Zustand
│   │   ├── api/                 # axios client
│   │   ├── hooks/
│   │   └── types/
│   ├── package.json             # T3.1 建立
│   ├── vite.config.ts           # T3.1 建立
│   ├── tailwind.config.js       # T3.1 建立
│   └── MODULE.md                # 前端開發守則
│
├── simulator/                   # 獨立 package（src layout，uv path dependency）
│   ├── pyproject.toml           # name=aquawatch-simulator
│   ├── README.md
│   └── src/
│       └── simulator/
│           ├── __init__.py      # re-export 公開介面
│           ├── profiles.py      # 池子情境（正常 / 缺氧 / 病害）
│           └── main.py          # CLI 主程式（前身 simulator.py，避 package 同名）
│
└── docs/
    ├── api-spec.md              # API 規格
    ├── data-model.md            # 資料模型 ER 圖
    ├── alert-rules.md           # 警報規則表
    ├── disease-rules.md         # 病害評分規則
    └── decisions/               # ADR（Architecture Decision Records）
        └── 0001-record-architecture-decisions.md
```

---

## 5. 資料模型

### 5.1 ER 概念圖

```
User (1) ──< (N) Pond (1) ──< (N) Reading
                  │
                  └──< (N) Alert
                  │
                  └──< (N) DailyReport
```

### 5.2 資料表規格

#### `users`
| 欄位 | 型別 | 說明 |
|------|------|------|
| id | INTEGER PK | |
| username | TEXT UNIQUE | 登入帳號 |
| line_token | TEXT NULL | LINE Notify token（暫存純文字，加密延後至 T5.1 實作 LINE 整合時處理） |
| created_at | DATETIME | UTC |

> Demo 階段不做完整登入系統，預設一個 `demo` 使用者。

#### `ponds`（養殖池）
| 欄位 | 型別 | 說明 |
|------|------|------|
| id | INTEGER PK | |
| user_id | INTEGER FK | |
| name | TEXT | 例：「A 池」 |
| species | ENUM | **鎖定列舉**：`white_shrimp`（白蝦）/ `tilapia`（吳郭魚）/ `grouper`（石斑）/ `milkfish`（虱目魚）/ `sea_bass`（金目鱸）/ `other`（逃生口）。新增其他物種需走 [ARCH] 修訂流程。 |
| volume_m3 | REAL | 池水量 |
| stocked_at | DATE | 放苗日期 |
| stocking_density | REAL | 放養密度（尾/m³） |
| status | ENUM | **鎖定列舉**：`active` / `paused` / `harvested` |
| created_at | DATETIME | UTC |

#### `readings`（感測器讀數，時序資料）
| 欄位 | 型別 | 說明 |
|------|------|------|
| id | INTEGER PK | |
| pond_id | INTEGER FK | |
| measured_at | DATETIME | UTC，索引欄位 |
| do_mg_l | REAL | 溶氧 |
| ph | REAL | 酸鹼值 |
| temp_c | REAL | 水溫 |
| salinity_ppt | REAL NULL | 鹽度（海水才有） |
| source | ENUM | **鎖定列舉**：`sensor` / `simulator` / `manual` |

> **索引**：`(pond_id, measured_at DESC)` 必建。

#### `alerts`（警報事件）
| 欄位 | 型別 | 說明 |
|------|------|------|
| id | INTEGER PK | |
| pond_id | INTEGER FK | |
| triggered_at | DATETIME | UTC |
| level | ENUM | **鎖定列舉**：`info` / `warning` / `critical` |
| category | ENUM | **鎖定列舉（T2.4 修訂）**：`do_critical` / `do_warning` / `do_predicted` / `ph_abnormal` / `temp_high` / `temp_low` / `anomaly` / `disease_risk`。原 `do_low` 拆為三個更精細的 DO 類別（即時門檻 / 持續 10 分鐘 / 30 分鐘預測）。 |
| message | TEXT | 中文說明 |
| metric_snapshot | JSON | 觸發當下的數值 |
| resolved_at | DATETIME NULL | UTC |

#### `daily_reports`（每日報表）
| 欄位 | 型別 | 說明 |
|------|------|------|
| id | INTEGER PK | |
| pond_id | INTEGER FK | |
| report_date | DATE | |
| summary_json | JSON | 當日均值、極值、警報統計 |
| pdf_path | TEXT NULL | 產出的 PDF 檔案路徑 |

---

## 6. API 規格（v1）

### 6.1 規範
- Base URL：`/api/v1`
- 全部回傳 JSON
- 時間統一使用 ISO 8601 + UTC
- 錯誤格式：`{ "error": { "code": "...", "message": "..." } }`

### 6.2 端點

| Method | Path | 說明 |
|--------|------|------|
| GET | `/ponds` | 列出所有池 |
| GET | `/ponds/{id}` | 單池詳情 |
| POST | `/ponds` | 新增池 |
| PATCH | `/ponds/{id}` | 修改池資訊 |
| GET | `/ponds/{id}/readings?range=1h\|24h\|7d&limit=N` | 取歷史讀數（升序）；limit 取最近 N 筆，hard cap 10000 |
| GET | `/ponds/{id}/latest` | 最新讀數 + 即時狀態 |
| POST | `/ponds/{id}/readings` | 推送單筆讀數（模擬器/感測器用） |
| POST | `/ponds/{id}/readings/batch` | 批次寫入（atomic，最多 1000 筆/次）。模擬器與資料補登用 |
| GET | `/ponds/{id}/risk` | 病害風險評分 |
| GET | `/alerts?status=open\|all&level=...&pond_id=N&since=<ISO8601>` | 警報列表（since 預設無限制；用於前端輪詢取增量） |
| POST | `/alerts/{id}/resolve` | 標記已處理 |
| GET | `/reports/daily?pond_id=&date=` | 取每日報表 |
| POST | `/reports/daily/generate` | 手動觸發報表產生 |

### 6.3 重要回應範例

**`GET /ponds/{id}/latest`**
```json
{
  "pond_id": 1,
  "measured_at": "2026-05-06T10:23:00Z",
  "metrics": {
    "do_mg_l": 5.8,
    "ph": 7.9,
    "temp_c": 28.4
  },
  "status": {
    "level": "normal",
    "do_trend": "stable",
    "predicted_do_30min": 5.6,
    "warnings": []
  }
}
```

**`GET /ponds/{id}/risk`**
```json
{
  "pond_id": 1,
  "evaluated_at": "2026-05-06T10:23:00Z",
  "risk_score": 32,
  "risk_level": "low",
  "top_factors": [
    { "factor": "temp_high", "weight": 0.4, "note": "水溫接近 WSSV 活躍區間" }
  ],
  "disclaimer": "[DEMO] 本評分基於文獻規則引擎，非實際病例訓練模型"
}
```

---

## 7. 警報規則（Alert Rules）

### 7.1 即時門檻警報

| 類別 | 觸發條件 | 等級 |
|------|---------|------|
| `do_critical` | DO < 3.0 mg/L | critical |
| `do_warning` | DO < 4.0 mg/L **持續** 10 分鐘（10 分鐘內所有 readings 皆 < 4.0，且至少 3 筆樣本） | warning |
| `do_predicted` | 線性外推 30 分內將跌破 4.0 | warning |
| `ph_abnormal` | pH < 6.5 或 > 9.0 | warning |
| `temp_high` | 溫度 > 32°C | warning |
| `temp_low` | 溫度 < 18°C | warning |
| `anomaly` | Isolation Forest 判定離群 | info |

### 7.2 警報去抖動
- 同 `(pond_id, category)` 30 分鐘內只觸發一次（含 resolved 也算過去觸發過，避免一 resolve 就立刻重複觸發）。
- 去抖動 cutoff 以 `reading.measured_at - 30min` 為錨點（不依賴 server now，避免時鐘漂移）。
- **`critical` 等級穿透去抖動**：架構書 §1 痛點 #1 是凌晨缺氧暴斃，30 分鐘的去抖動限制 critical 等於警報系統「偽裝在保護」實際沒在保護。當蝦命關天，去抖動讓步。
- `critical` 等級立即推播 LINE Notify（T5.1），其他等級每小時彙整一次（T5.x）。

---

## 8. AI 模組

### 8.1 異常偵測（Anomaly Detection）
- **演算法**：Isolation Forest（sklearn）
- **特徵**：DO、pH、溫度的當前值 + 30 分鐘變化率
- **訓練資料**：模擬器產生的 7 天「正常」資料
- **更新頻率**：每日凌晨重訓
- **輸出**：是否離群（bool）+ 異常分數

### 8.2 病害風險評分（Disease Risk）
- **方法**：規則引擎（不是機器學習模型）
- **依據**：水產病理學文獻 + 阿恩課程筆記
- **參考規則**（之後寫進 `docs/disease-rules.md`）：

| 病害 | 高風險條件（簡化版） |
|------|---------------------|
| WSSV | 溫度 22–28°C + 水質劇烈變動 |
| EHP | 高放養密度 + DO 長期偏低 + 飼料轉換率異常 |
| NNV | 仔稚魚期 + 溫度突升 |

- **輸出**：0–100 分數 + Top 3 風險因子 + 文獻引用
- **必須標註**：`[DEMO]` 規則引擎，非真實訓練模型

### 8.3 DO 預測
- **方法**：簡單線性回歸（最近 30 分鐘斜率外推）
- **理由**：可解釋、夠用、不過度工程
- **輸出**：預計 30 分鐘後 DO 值

---

## 9. 前端頁面規格

### 9.1 `Dashboard`（多池總覽）
- 顯示所有池的卡片，紅黃綠燈狀態
- 卡片內容：池名、物種、即時 DO/pH/溫度、最後更新時間、風險分數
- 點卡片進入 `PondDetail`

### 9.2 `PondDetail`（單池詳情）
- 上半：三個即時數值大字 + 趨勢箭頭
- 中段：1h / 24h / 7d 切換的折線圖（Recharts）
- 下半：未處理警報列表 + 風險因子分析
- 右側固定面板：池基本資料、放苗天數

### 9.3 `Alerts`（警報中心）
- 表格：時間、池、類別、訊息、等級、狀態
- 篩選：等級、池、時間範圍
- 一鍵標記已處理

### 9.4 `Reports`（日誌報表）
- 日曆檢視，點日期看該日彙整
- 可匯出 PDF（後端產生）

### 9.5 RWD 要求
- 手機優先設計（養殖戶在池邊用手機看）
- 斷點：sm 640、md 768、lg 1024
- Dashboard 在手機上每行 1 卡，平板 2 卡，桌機 3 卡

---

## 10. 開發任務清單（Claude Code 依序執行）

> 每完成一個 task 必須停下來，等待 review。

### 修訂版時程（決策於 2026-05-06）

| 週次 | 任務 | 產出 |
|------|------|------|
| W1 | Phase 1 全部 | 模擬器能餵資料進 SQLite |
| W2 | Phase 2 全部 | API 跑得起來，Postman 可測 |
| W3 | Phase 3 + Phase 4 部分（T4.1、T4.3） | 可 demo 的網頁版 |
| W3 末 | T6.4（提前） | 公開 URL（Vercel + Render） |
| 拿到面試後 | Phase 4 剩餘 + Phase 5 + Phase 6 其他 | 完整包裝加分項 |

### Phase 1：地基（W1）— 必做
- [ ] T1.1 建立目錄結構與空檔案
- [ ] T1.2 後端 FastAPI hello world + SQLite 連線
- [ ] T1.3 完成所有 SQLAlchemy models 與 Pydantic schemas
- [ ] T1.4 寫資料庫初始化腳本（建表 + seed demo user/池）
- [ ] T1.5 模擬器 v1：可產生「正常」水質資料並 POST 至 `/readings`

### Phase 2：核心 API（W2）— 必做
- [ ] T2.1 `/ponds` CRUD
- [ ] T2.2 `/readings` 寫入 + 查詢（含時間範圍）
- [ ] T2.3 `/ponds/{id}/latest` 含 DO 預測
- [ ] T2.4 警報引擎 v1（即時門檻）+ alerts API
- [ ] T2.5 後端單元測試覆蓋以上

### Phase 3：前端骨架（W3）— 必做
- [ ] T3.1 Vite + React + Tailwind 初始化
- [ ] T3.2 axios client + Zustand store
- [ ] T3.3 Dashboard 頁面（讀真實 API）
- [ ] T3.4 PondDetail 頁面 + Recharts 折線圖
- [ ] T3.5 RWD 調整

### Phase 4：智慧層（W3-W4）— 部分必做
- [ ] T4.1 模擬器 v2：支援「缺氧」「病害情境」profiles **（W3 必做）**
- [ ] T4.3 病害風險規則引擎 + `/risk` API **（W3 必做）**
- [ ] T4.2 Isolation Forest 異常偵測模組（可選 / 拿到面試後執行）
- [ ] T4.4 前端風險儀表板元件 **（W3 必做）**

### Phase 6：部署（W3 末）— 提前執行
- [ ] T6.4 部署至 Vercel + Render **（W3 末必做，取得公開 URL 用於投履歷）**

### Phase 5：通知與報表（拿到面試後執行 / 可選）
- [ ] T5.1 LINE Notify 整合（可選）
- [ ] T5.2 警報去抖動邏輯（可選）
- [ ] T5.3 每日報表產生器（APScheduler）（可選）
- [ ] T5.4 PDF 匯出（reuse 既有 PDF 經驗）（可選）
- [ ] T5.5 前端 Alerts + Reports 頁（可選）

### Phase 6：包裝其他（拿到面試後執行 / 可選）
- [ ] T6.1 完善 README（含截圖、使用情境）（可選）
- [ ] T6.2 撰寫技術部落格文章（可選）
- [ ] T6.3 錄製 90 秒 Demo 影片（DJI Pocket 3）（可選）
- [ ] T6.5 GitHub repo 整理（標籤、release）（可選）

---

## 11. 命名與程式風格

- **Python**：遵循 PEP 8 + ruff 預設
- **TypeScript**：ESLint + Prettier 預設
- **變數命名**：英文，避免縮寫（`pond_id` 不要寫 `pid`）
- **API 路徑**：複數名詞（`/ponds` 不是 `/pond`）
- **資料庫欄位**：snake_case
- **前端元件**：PascalCase
- **註解語言**：中文，但保留英文技術術語（如 Isolation Forest）

---

## 12. 不該做的事（明確排除）

- ❌ 不做使用者註冊登入流程（Demo 用固定帳號）
- ❌ 不做設備控制（只監控不下指令到水車/投料機）
- ❌ 不做付費功能、訂閱方案
- ❌ 不接真實感測器（除非後期阿恩決定加碼）
- ❌ 不用 microservice、不用 Kubernetes、不用 message queue
- ❌ 不引入 Redux、不引入 GraphQL
- ❌ 不寫深度學習模型（Isolation Forest 是上限）

---

## 13. 變更管理

修改本文件需在 commit message 中註明 `[ARCH]`，並同時在兩處更新：

1. **`README.md` Changelog 區塊**：簡短一行索引（含 commit hash 與一句話描述）
2. **`CHANGELOG.md`（專案根，Keep a Changelog 格式）**：人類可讀詳細版，按 task 為單位（Added / Changed / Fixed / Coverage 分類）

兩者並存的職責分離：
- README Changelog = 「`[ARCH]` 修訂索引」，幫助快速 grep 架構異動歷史
- CHANGELOG.md = 「人類可讀的版本紀錄」，給未來的自己 / 合作者 / 面試官看

Claude Code 不得在未更新本文件的情況下偏離規格。
