# ADR-0002: src layout for Python packages

- **狀態**：Accepted
- **日期**：2026-05-06
- **決策者**：阿恩
- **參考 commits**：[`03418d9`](https://github.com/) — T1.4 simulator package 設定踩雷與切換 src layout 的修正

---

## 背景（Context）

T1.4 第一次把 `simulator/` 設定為可被 backend 透過 uv path dependency import 的 Python package 時，採用 flat layout：

```
simulator/
├── pyproject.toml
├── __init__.py
├── profiles.py
└── simulator.py        ← 與 package 同名的 module
```

預期行為：editable install 後 `import simulator` 載入 `simulator/__init__.py`，
`from simulator.profiles import ...` 載入 `simulator/profiles.py`。

實際行為：hatchling editable install 把 `simulator/` 加進 `sys.path`，導致：

- `import simulator` 找到 **`simulator/simulator.py`** 並把它當作 top-level module 載入
- `simulator.__file__` 指向 `simulator/simulator.py` 而非 `simulator/__init__.py`
- `simulator.__path__` 不存在（因為被當作 module 不是 package）

根因是名稱衝突：package 名 `simulator/` 與檔案名 `simulator.py` 同名，當 `simulator/` 被加進 `sys.path` 後，Python 看到的是 namespace 內的 `simulator.py` 而不是上層的 `simulator/` package。

---

## 決策（Decision）

採用 **src layout**：將 package 內容包進 `src/<package_name>/`：

```
simulator/
├── pyproject.toml
├── README.md
└── src/
    └── simulator/
        ├── __init__.py
        ├── profiles.py
        ├── streaming.py
        ├── sinks.py
        └── main.py        ← 改名自 simulator.py
```

對應的 hatchling 設定：

```toml
[tool.hatch.build.targets.wheel]
packages = ["src/simulator"]
```

editable install 會把 `src/` 加進 `sys.path`，`import simulator` 找到 `src/simulator/__init__.py`，namespace 乾淨無歧義。

**所有後續本專案 Python package 一律使用 src layout**（例如未來可能新增的 `aquawatch-shared`、`aquawatch-cli`）。

---

## 後果（Consequences）

**正面**：

- 消除 package / module 名稱衝突的所有可能性
- 與 PyPA 推薦的 packaging 標準一致（[Python Packaging User Guide §src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)）
- 測試在 `tests/` 下不會意外 import 到「未安裝但目錄存在的 package」（src layout 強制走已安裝路徑）
- 未來新增 package 有清楚範本可循，避免再踩同雷

**負面**：

- 增加一層巢狀目錄（`src/`）
- 從 backend 引用程式碼時的相對路徑變長（`../simulator/src/simulator/...`），但實際 import 仍寫 `from simulator import ...`，使用者無感
- `ARCHITECTURE.md` §4 的目錄樹需更新（已於 commit `03418d9` 同步）

**追蹤**：

- 若未來新增 package 仍有人選 flat layout，code review 階段引用本 ADR 駁回。
