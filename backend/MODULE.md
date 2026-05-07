# Backend MODULE.md — 後端開發守則

> 本文件繼承自 `ARCHITECTURE.md`。如有衝突以架構書為準。

---

## 套件管理（uv，鎖定）

使用 [uv](https://github.com/astral-sh/uv)，產出 `pyproject.toml` 與 `uv.lock`，**不維護** `requirements.txt`。

### 首次設定（clone 專案後）

```bash
cd backend
cp .env.example .env       # 複製環境變數範本，依需要修改
uv sync                    # 依 pyproject.toml + uv.lock 安裝所有依賴
```

### 常用指令備忘（皆需在 `backend/` 內執行）

```bash
# 啟動開發 server（http://localhost:8000）
uv run uvicorn app.main:app --reload --port 8000

# Swagger UI / ReDoc
#   http://localhost:8000/docs
#   http://localhost:8000/redoc

# 健康檢查
#   http://localhost:8000/api/v1/health

# 測試
uv run pytest                                    # 跑全部測試
uv run pytest tests/test_health.py -v            # 單檔，verbose
uv run pytest -k "health" -v                     # 依名稱過濾

# Lint / 格式化
uv run ruff check .                              # 檢查
uv run ruff check . --fix                        # 自動修
uv run ruff format .                             # 格式化

# 資料庫初始化（詳見「資料庫初始化」章節）
uv run python -m app.init_db                     # 純建表（冪等）
uv run python -m app.seed_db                     # 灌 demo 資料（已 seed 會 raise）
uv run python -m app.reset_db                    # drop + init + seed（dev 用，prod 拒絕）
uv run python -m app.reset_db --no-seed          # 只重建表，不灌資料

# Alembic
uv run alembic current                           # 顯示當前 migration revision
uv run alembic history                           # 列出所有 migration
uv run alembic check                             # 比對 metadata 與 DB schema
uv run alembic revision --autogenerate -m "..."  # 產生 migration
uv run alembic upgrade head                      # 套用所有 pending migration

# 依賴管理
uv add <package>                                 # 新增 runtime 依賴
uv add --dev <package>                           # 新增 dev 依賴
uv remove <package>                              # 移除依賴
uv lock --upgrade                                # 升級 lockfile
```

---

## 開發守則

1. **註解語言**：繁體中文，技術名詞保留英文。
2. **變數命名**：英文，snake_case。
3. **每個服務模組必須有對應的 `tests/test_<module>.py`**（架構書 §0.5）。
4. **每個 API endpoint 必須有 OpenAPI 描述**（FastAPI 自動產生 + 補 docstring + Pydantic response_model）。
5. **資料庫欄位**：snake_case；模擬資料的 `source` 欄位必須能與真實資料區分（架構書 §5.2）。
6. **環境變數**：透過 `app/config.py` 讀取，不在程式中寫死 token / 密鑰。
7. **API 路徑**：複數名詞（`/ponds`，不是 `/pond`），統一前綴 `/api/v1`。
8. **commit 前**：`uv run ruff check .` + `uv run pytest` 必須通過。

---

## Async Query Conventions（金科玉律）

本專案 ORM 全面採用 SQLAlchemy 2.0 async + `lazy="raise_on_sql"` 嚴格模式。
任何違反以下規則會在 runtime 噴 `InvalidRequestError: ... is not available due to lazy='raise_on_sql'`，**測試時 `tests/test_models.py::test_lazy_load_raises_without_eager` 會抓到**。

### 規則

1. **所有跨關聯 query 必須顯式 eager load**：
   ```python
   # ✅ 正確
   pond = (await session.execute(
       select(Pond).where(Pond.id == 1).options(
           selectinload(Pond.readings),
           selectinload(Pond.alerts),
       )
   )).scalar_one()

   # ❌ 錯誤：runtime 會噴 InvalidRequestError
   pond = (await session.execute(select(Pond).where(Pond.id == 1))).scalar_one()
   _ = pond.readings
   ```

2. **不可在 `commit` / `refresh` 後讀取未預先 load 的關聯**：
   `expire_on_commit=False` 已關閉自動 expire，但仍不會自動 lazy load 關聯。

3. **eager load 策略選擇**：
   - 一對多／多對多 → `selectinload`（額外發 IN query，無 cartesian product）
   - 一對一／多對一 → `joinedload`（同 query JOIN，省一次往返）

4. **N+1 防線**：每個 endpoint 開發時，跑 `engine.echo=True` 觀察實際 SQL，確認 query 數量符合預期。

5. **scope**：以上規則只適用於 web request handler 與背景 service。一次性 script（如 `init_db.py`）不需嚴格遵守，但仍建議顯式 load 以保持風格一致。

### 違反時的錯誤訊息範例

| lazy 設定 | 違反時噴的 exception | 何時看到 |
|-----------|---------------------|----------|
| `lazy="raise_on_sql"`（本專案） | `sqlalchemy.exc.InvalidRequestError`（含字串 `raise_on_sql`） | 守門設計，明示告訴你「這裡需要 eager load」 |
| `lazy="select"`（SQLAlchemy 預設）+ async session | `sqlalchemy.exc.MissingGreenlet` | 預設懶載入碰上 async：背景無 greenlet 可發 SQL |

兩者根因相同：**async session 在無 greenlet 環境嘗試發 lazy SQL**。
看到任一錯誤訊息 → 找最近的 `select(...)`，補上 `.options(selectinload(...))` 或 `.options(joinedload(...))`。

### 具體應用：endpoint 設計時的 eager load 決策

| Endpoint 類型 | 範例 | 是否 eager load |
|--------------|------|----------------|
| 列表（list） | `GET /ponds` | **不** eager load。回 `list[PondRead]`，PondRead 不含關聯欄位。一次 query 即可，無 N+1 風險 |
| 詳情（detail） | `GET /ponds/{id}` | **不** eager load。Read schema 不含關聯欄位 → 沒必要載 |
| 詳情含關聯 | `GET /ponds/{id}/latest`（T2.3） | eager load `selectinload(Pond.readings)`，response schema 才能 include 最新讀數 |
| 詳情含 user 資訊 | `GET /alerts`（T2.4） | eager load `joinedload(Alert.pond).joinedload(Pond.user)`（多對一鏈，joinedload 一次 JOIN 完） |

**規則**：response schema 含什麼關聯欄位，就 eager load 什麼。不為「以防萬一」過度 load，也絕不依賴 lazy（`lazy="raise_on_sql"` 下會炸）。

### 時序查詢必走複合索引

所有 `WHERE pond_id=X AND measured_at >= Y` 形態的 query 自動命中 `ix_readings_pond_measured (pond_id, measured_at)`，**不需手寫 hint**。Code review 時若看到大時間範圍 query 跑很慢，先用 `EXPLAIN QUERY PLAN` 確認索引是否被優化器採用：

```sql
EXPLAIN QUERY PLAN
SELECT * FROM readings
WHERE pond_id = 1 AND measured_at >= '2026-01-01'
ORDER BY measured_at DESC LIMIT 10;
```

輸出應含 `USING INDEX ix_readings_pond_measured`。若沒有 → 優化器選錯計畫，需檢查 query 是否寫成阻礙索引的形式（如 `WHERE date(measured_at) = ...` 函式包欄位）。

由 `tests/api/test_readings.py::test_list_readings_uses_index` 守護。

---

## 資料庫初始化

本專案有三支 DB 操作腳本，使用情境對照表：

| 情境 | 用哪支 | 備註 |
|------|--------|------|
| 第一次起步、空 DB | `init_db.py` → `seed_db.py` | 兩步分開跑；對應「建表 + 灌資料」 |
| 改 schema 後想清空重來（dev） | `reset_db.py` | drop → init → seed 一條龍；prod 環境會 raise |
| 改 schema 後想清空重來（dev，不灌資料） | `reset_db.py --no-seed` | 純重建表 |
| 部署到生產 | `alembic upgrade head` | 不建表也不灌；走標準 migration |

職責分離：

- `init_db.py` = schema 操作（`Base.metadata.create_all`），冪等。
- `seed_db.py` = 資料操作。重複呼叫 raise，明示請改用 `reset_db.py`。
- `reset_db.py` = dev quality-of-life。**prod 環境（`APP_ENV=prod`）直接拒絕執行**。

### Demo 資料內容

`seed_db.py` 產生：

- 1 個使用者（`username="demo"`）
- 3 個池：A 白蝦（60 天前放苗，7 天 readings）/ B 吳郭魚（30 天前放苗，7 天 readings）/ C 金目鱸（5 天前放苗，5 天 readings）
- 共 ~2736 筆 readings（`source="simulator"`），符合日週期物理模型

模擬邏輯在 `simulator/src/simulator/profiles.py`，由 `seed_db` 透過 uv path dependency import。

---

## Service 層約定

`app/services/` 為純函式商業邏輯層。

### 規則

1. **純函式優先**：盡量寫成 stateless function，輸入純資料（tuple / dataclass / list），輸出純資料 / 純值
2. **不依賴 SQLAlchemy Session**：service 函式不接 `AsyncSession` 參數；ORM 物件由 router 端抽出純資料後再傳入。便於單元測試 + 未來在 worker / CLI / 前端重用
3. **時鐘獨立**：演算法的 cutoff 用「資料端時間錨點」（如最後一筆 `measured_at`）而非 `datetime.now()`，避免 sensor / server 時鐘漂移造成的 silent bug
4. **自我守備**：函式對 None / 空序列等邊界輸入要自我守備（回 None 或預設值），不依賴呼叫端紀律

### 範例

```python
# ✅ service 層（app/services/predictor.py）
def predict_do_30min(readings: Sequence[tuple[datetime, float]]) -> float | None:
    if len(readings) < 2:
        return None
    ...

# ✅ router 端抽資料後呼叫
points = [(r.measured_at, r.do_mg_l) for r in orm_readings]
prediction = predict_do_30min(points)

# ❌ 錯誤：service 直接吃 ORM Session
async def predict_do_30min(db: AsyncSession, pond_id: int) -> float | None: ...
```

---

## 測試覆蓋率原則

**我們不追求 100% coverage**。當前數字（**~99%**）反映的是「業務邏輯模組充分測試 + boilerplate 適度標 pragma」的結果。

### 目標（依模組類型分層）

| 模組類型 | 目標 | 範例 | 理由 |
|----------|------|------|------|
| `app/services/`（純函式商業邏輯） | **≥ 90%** | predictor、alert_engine | 業務正確性的核心，必須充分測試 |
| `app/api/`（HTTP endpoint） | **≥ 90%** | ponds、readings、alerts、status | 對外契約，每條路徑都該守護 |
| `app/models/` + `app/schemas/`（資料層） | **100%** 自然達成 | — | 純 declarative，宣告即正確 |
| `app/main.py`（lifespan、handler） | **≥ 60%** | — | Boilerplate；lifespan body 難測 |
| `app/database.py`（engine、PRAGMA hook） | **≥ 60%** | — | Boilerplate |
| CLI 腳本（init_db / seed_db / reset_db） | omit 不算 | — | 由 ORM 與 service 層測試間接覆蓋 |

### `# pragma: no cover` 使用準則

- ✅ **defensive raise / early return**：呼叫端守備已涵蓋的不可達分支
- ✅ **CLI `if __name__ == "__main__":`** 入口（已在 `[tool.coverage.report] exclude_lines` 全域排除）
- ✅ **`KeyboardInterrupt` handler**：互動中斷在 in-process 測試難精確觸發
- ✅ **PG-only / SQLite-only 分支**：環境一致性下不會走的 path
- ❌ **絕不**為了衝 100% 標 pragma 在「真有業務意義但懶得測」的程式碼上

### 跑覆蓋率

```bash
cd backend
uv run pytest --cov=app --cov=simulator --cov-report=term-missing --cov-report=html
# 報告：htmlcov/index.html
# 終端：term-missing 顯示 missing line numbers
```

更新徽章：

```bash
uv run pytest --cov=app --cov=simulator --cov-report=xml
PYTHONUTF8=1 uv run genbadge coverage -i coverage.xml -o badges/coverage.svg
git add badges/coverage.svg && git commit -m "chore: refresh coverage badge"
```

> `# TODO(T6.4): 部署設定 CI 後，coverage 徽章改用 GitHub Actions 自動產生 + commit，避免本地手動 regenerate 的 dirty diff`

---

## 測試組織約定

專案級規約（不只 Windows，跨平台都需要）。

### 1. 多 testpaths 共存時 `tests/` 不放 `__init__.py`

本專案 `backend/tests/` 與 `simulator/tests/` 兩個 test 目錄都掛在 backend 的 `pytest testpaths` 下。pytest 用 rootdir-relative 路徑為測試模組命名，**只要任一 `tests/` 含 `__init__.py`，pytest 就會嘗試把所有測試模組納入同一個 `tests` package**，導致 `ModuleNotFoundError: No module named 'tests.test_xxx'`。

**規則**：`tests/` 目錄一律不放 `__init__.py`。子目錄（如 `tests/api/`）也不放。

未來若新增第三個 package（例：`shared-libs/tests/`），照樣不放 `__init__.py`，testpaths 加入即可。

### 2. 測試檔命名

- 一律 `test_<module>.py`
- 類別式測試命名 `Test<Class>:`（本專案目前都用函式式）

### 3. 測試目錄分層

| 測試類型 | 路徑 |
|----------|------|
| ORM / models 純資料層 | `tests/test_models.py` |
| Service layer（T2.4 之後） | `tests/services/test_<service>.py` |
| HTTP API endpoint | `tests/api/test_<resource>.py` |
| Seed / DB 操作腳本 | `tests/test_seed.py` 等 |

---

## Windows 環境踩雷紀錄

未來踩到新雷往這加。

### 1. `configparser` 讀 `.ini` / `.cfg` 不可含中文

**症狀**：`alembic current` / `alembic check` 等指令噴 `UnicodeDecodeError: 'cp950' codec can't decode byte ...`。

**根因**：Windows Python 預設用 locale 編碼（zh-TW 機器是 cp950）讀 `configparser` 設定檔。`.ini` / `.cfg` 內出現任何 UTF-8 中文字元就會炸。

**對策**：所有 `configparser` 讀取的設定檔（目前只有 `alembic.ini`）註解一律寫英文。Python 程式碼 / Markdown / `.toml` / `.env` 不受影響（用 UTF-8 讀）。

### 2. CLI `print()` 中文 / Unicode 字元在 Windows console mojibake

**症狀**：`uv run python -m app.reset_db` 噴 `UnicodeEncodeError: 'cp950' codec can't encode character '✓'` 或顯示亂碼。

**根因**：Windows Python 預設將 `sys.stdout` 用 cp950 編碼，無法輸出非 cp950 字元（`✓` `✗` `中文` 等）。

**對策**：CLI 對使用者的訊息（`print()`）寫純 ASCII 英文。Logger 記錄可保留中文（記到檔案會正確，console 顯示亂碼但不影響程式邏輯）。

> **TODO(T6.4): logger 編碼問題** — 部署到 Linux container 時統一處理：在 `Dockerfile` / `render.yaml` 設 `PYTHONIOENCODING=utf-8`。Linux container console 預設 UTF-8，logger 中文會正確顯示。Windows 本地開發暫不修（PowerShell vs cmd vs Windows Terminal 行為各異，修了還會出新狀況；最終部署環境是 Linux 自然解決）。

### 3. uvicorn 舊 process 殘留導致改了 code 看不到效果

**症狀**：剛剛改了 `main.py` 加新 router，啟動 uvicorn，瀏覽器仍看到舊版（404 / 找不到新 endpoint）。新 uvicorn log 顯示 `[Errno 10048] error while attempting to bind on address`。

**根因**：之前在背景啟動的 uvicorn 沒被乾淨關閉（`kill $PID` 在 git-bash 下對 Windows native process 不總是有效），舊 process 仍佔 port，新 process 啟動後立即 shutdown，但 curl 連到的是舊 process。

**對策**：

```powershell
# PowerShell 強制關掉指定 port 的 listener
Get-NetTCPConnection -LocalPort 8000 -State Listen -EA 0 | %{ Stop-Process -Id $_.OwningProcess -Force -EA 0 }
```

或乾脆換個 port 啟動驗證（`--port 8770`）。長期解：不要在 git-bash 用 `&` 背景跑 uvicorn；用 PowerShell 的 `Start-Process` 或開另一個 terminal window。

### 4. genbadge 讀 coverage.xml 時 cp950 編碼炸（中文路徑）

**症狀**：`uv run genbadge coverage -i coverage.xml -o badges/coverage.svg` 噴 `UnicodeDecodeError: 'cp950' codec can't decode byte 0x8c`。

**根因**：`coverage.xml` 含中文路徑（`C:\Users\st098\OneDrive\桌面\養殖專案\...`），genbadge 內部 `open()` 用 Windows locale 編碼讀檔。

**對策**：跑 genbadge 時設 `PYTHONUTF8=1`：

```bash
PYTHONUTF8=1 uv run genbadge coverage -i coverage.xml -o badges/coverage.svg
```

或在 cmd 用 `set PYTHONUTF8=1 &&`、PowerShell 用 `$env:PYTHONUTF8=1;`。

### 5. SQLite 檔案被 Windows process lock 後無法刪除

**症狀**：`rm aquawatch.db` 回 `Device or resource busy`。

**根因**：dev server（uvicorn）或測試 process 還握著 file handle，OneDrive 同步也可能延遲釋放。

**對策**：執行 `reset_db.py` / `rm` 前先 `Ctrl+C` 關掉 dev server。若仍被 lock，等 5 秒讓 OneDrive sync 完成。

---

## 任務追蹤

當前任務見 `ARCHITECTURE.md` §10。每完成一個 task 就停下等 review，**禁止連續執行多個 task**（CLAUDE.md §2）。
