# aquawatch-simulator — 水質感測器模擬器

獨立可執行的 Python CLI，產出符合日週期物理模型的水質讀數（DO / pH / 溫度 / 鹽度），透過三種 sink（stdout / file / http）輸出。透過 uv path dependency 也可被 backend 直接 `import` 重用算法。

---

## 安裝

simulator 目前透過 backend 的 uv workspace 連線（`backend/pyproject.toml [tool.uv.sources]`）。從 `backend/` 執行 `uv sync` 即會 editable install 本 package。CLI entry point 註冊為 `aquawatch-simulator`。

---

## 用法

```bash
# 印到 stdout（適合 dev 觀察）
uv run aquawatch-simulator --pond-id 1 --output stdout

# 寫進檔案（JSON Lines, LF 換行）
uv run aquawatch-simulator --pond-id 1 \
    --output file --output-path readings.jsonl

# POST 至 backend API（T2.2 endpoint 完成後可實際接通）
uv run aquawatch-simulator --pond-id 1 \
    --output http --http-url http://localhost:8000

# 限時 30 秒、每秒一筆
uv run aquawatch-simulator --pond-id 1 \
    --duration-seconds 30 --interval-seconds 1

# 指定物種與淡水池（鹽度傳 -1）
uv run aquawatch-simulator --pond-id 2 \
    --species tilapia --salinity -1
```

---

## 參數一覽

| flag | 預設 | 說明 |
|------|------|------|
| `--pond-id` | 必填 | 目標池 id |
| `--interval-seconds` | `10` | 取樣間隔（秒）。真實感測器頻率傳 `600` |
| `--demo-mode` | off | `--interval-seconds 10` 的明示糖衣（與 `--interval-seconds` 互斥） |
| `--duration-seconds` | 無限 | 限時執行；省略則跑到 Ctrl+C |
| `--profile` | `normal` | `normal` / `low_oxygen` / `disease`（後二者 T4.1 才實作） |
| `--species` | `white_shrimp` | 物種代碼（見 `SPECIES_OFFSETS`） |
| `--salinity` | `18.0` | 鹽度基準（ppt）；傳 `-1` = 淡水 |
| `--rng-seed` | `None` | 確定性種子；省略 = 真隨機（live demo 預設） |
| `--output` | `stdout` | sink 類型 |
| `--output-path` | `""` | `--output=file` 必填 |
| `--http-url` | `""` | `--output=http` 必填，須含 `http://` 或 `https://` |

---

## Live Demo 行為說明

CLI **預設不帶 `--rng-seed`**，每次執行產生的 noise 都不同，讓現場觀眾看到「資料真的在流」而非錄影回放。

如需重現特定資料序列（測試、截圖、bug 重現），加 `--rng-seed 42` 走確定性模式：

```bash
# 每次跑都產出完全相同的 90 筆資料（測試用）
uv run aquawatch-simulator --pond-id 1 \
    --rng-seed 42 \
    --duration-seconds 90 --interval-seconds 1
```

---

## 物理模型

每筆 reading 由 cosine 日週期模型加上常態 noise 產生（詳見 [`src/simulator/profiles.py`](src/simulator/profiles.py)）：

| 指標 | 中心 | 振幅 | 高峰時間（local） | 噪音 σ |
|------|------|------|------------------|--------|
| DO（mg/L） | 7.5 | ±2.5 | 15:00 | 0.15 |
| 溫度（°C） | 27.0 | ±1.5 | 15:00 | 0.05 |
| pH | 8.0 | ±0.25 | 15:00 | 0.02 |

DO 高峰落後正午 3 小時，反映「藻類光合作用累積峰值」生物學現象。低點落在 03:00（夜間呼吸消耗 + 黎明前藻類停止產氧）。

不同物種有 DO / 溫度的中心偏移（見 `SPECIES_OFFSETS`）：例如白蝦高密度耗氧 → DO 偏移 -0.5、偏好溫水 → 溫度偏移 +0.5。

---

## 情境（Profiles）

- `normal` ✅ — T1.5 已實作
- `low_oxygen` 🚧 — T4.1
- `disease` 🚧 — T4.1

T4.1 之前呼叫後二者會 `raise NotImplementedError`。

---

## 輸出格式

JSON Lines（每行一筆獨立 JSON，標準 [NDJSON](https://github.com/ndjson/ndjson-spec)）：

```json
{"pond_id": 1, "measured_at": "2026-05-06T12:34:56+00:00", "do_mg_l": 5.8, "ph": 7.9, "temp_c": 28.4, "salinity_ppt": null, "source": "simulator"}
```

`source` 永遠為 `"simulator"`，與真實感測器資料 (`"sensor"`) 在 schema 上可區分（架構書 §5.2）。

---

## HTTP sink 失敗策略

`--output http` 時 backend 不可用：

- 任何 HTTP / 連線錯誤都 log 至 stderr 後繼續產生下一筆，**不 retry、不 raise**
- 連續 10 次失敗後 stderr 印大字警告（不停掉模擬器；現場 demo 時人類能看到 server 掛了）
- 失敗 log 格式：`[HTTP_ERROR] {timestamp} pond_id={X} status={code} elapsed_ms={Y}`

設計意圖：模擬器是「資料源」，後端是否在線不該影響它運作。
