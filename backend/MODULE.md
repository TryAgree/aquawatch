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

## 任務追蹤

當前任務見 `ARCHITECTURE.md` §10。每完成一個 task 就停下等 review，**禁止連續執行多個 task**（CLAUDE.md §2）。
