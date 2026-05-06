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

# 資料庫
uv run python -m app.init_db                     # 建表（dev / 一鍵起步用，冪等）
uv run alembic current                           # 顯示當前 migration revision
uv run alembic history                           # 列出所有 migration
uv run alembic check                             # 比對 metadata 與 DB schema
uv run alembic revision --autogenerate -m "..."  # 產生 migration（T1.4 之後才用）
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

```
sqlalchemy.exc.InvalidRequestError:
'Pond.readings' is not available due to lazy='raise_on_sql'
```

看到這個訊息 → 找最近的 `select(...)`，補上 `.options(selectinload(...))`。

---

## 任務追蹤

當前任務見 `ARCHITECTURE.md` §10。每完成一個 task 就停下等 review，**禁止連續執行多個 task**（CLAUDE.md §2）。
