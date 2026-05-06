# Backend MODULE.md — 後端開發守則

> 本文件繼承自 `ARCHITECTURE.md`。如有衝突以架構書為準。

---

## 套件管理（uv，鎖定）

使用 [uv](https://github.com/astral-sh/uv)，產出 `pyproject.toml` 與 `uv.lock`，**不維護** `requirements.txt`。

### 常用指令備忘

```bash
uv sync                                  # 依 pyproject.toml + uv.lock 安裝依賴
uv add <package>                         # 新增依賴並寫回 pyproject.toml
uv add --dev <package>                   # 新增開發依賴
uv remove <package>                      # 移除依賴
uv run pytest                            # 跑測試
uv run ruff check .                      # Lint
uv run ruff format .                     # 格式化
uv run uvicorn app.main:app --reload     # 啟動後端（開發模式）
```

---

## 開發守則

1. **註解語言**：繁體中文，技術名詞保留英文。
2. **變數命名**：英文，snake_case。
3. **每個服務模組必須有對應的 `tests/test_<module>.py`**（架構書 §0.5）。
4. **每個 API endpoint 必須有 OpenAPI 描述**（FastAPI 自動產生 + 補 docstring）。
5. **資料庫欄位**：snake_case；模擬資料的 `source` 欄位必須能與真實資料區分（架構書 §5.2）。
6. **環境變數**：透過 `app/config.py` 讀取，不在程式中寫死 token / 密鑰。
7. **API 路徑**：複數名詞（`/ponds`，不是 `/pond`）。
8. **commit 前**：`uv run ruff check .` + `uv run pytest` 必須通過。

---

## 任務追蹤

當前任務見 `ARCHITECTURE.md` §10。每完成一個 task 就停下等 review，**禁止連續執行多個 task**（CLAUDE.md §2）。
