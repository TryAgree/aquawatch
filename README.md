# AquaWatch — 水產養殖場智慧監控系統

> 為小型家庭式養殖戶設計的水質監控、病害早期預警與日誌報表系統。

**狀態**：🚧 Phase 1: Skeleton

---

## 一句話描述

整合 IoT 模擬器、FastAPI 後端、React 儀表板與規則引擎風險評分，協助養殖戶在凌晨缺氧或病害爆發前提早處置。

---

## Quick Start

> 待 Phase 1 完成後填入。

```bash
# (TODO: T1.2 後填入後端啟動指令)
# (TODO: T3.1 後填入前端啟動指令)
# (TODO: T1.5 後填入模擬器啟動指令)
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

## Changelog

格式：`[type] YYYY-MM-DD — 說明`。`[ARCH]` 代表異動 `ARCHITECTURE.md`。

- `[ARCH]` 2026-05-07 — §5.2 alert.category 列舉重定義（原 `do_low` 拆為 `do_critical` / `do_warning` / `do_predicted`，新增 `temp_low`）；§6.2 `/alerts` 加 `?since=<ISO8601>` 參數；§7.1 補完 do_warning 持續判定（連續且 ≥ 3 筆樣本）；§7.2 補 critical 穿透去抖動的設計依據（架構書 §1 痛點 #1）。
- `[ARCH]` 2026-05-07 — §6.2 新增 `POST /ponds/{id}/readings/batch`（最多 1000 筆/次，atomic）；補完 `?range&limit` 描述。
- `[ARCH]` 2026-05-06 — §4 simulator 改為 src layout（`simulator/src/simulator/{__init__.py, profiles.py, main.py}`），並把原 `simulator.py` 改名 `main.py` 解決 flat layout 下 package/module 同名衝突。透過 uv path dependency 讓 backend 可 import。
- `[ARCH]` 2026-05-06 — §5.2 標註所有 enum 欄位的鎖定列舉值（`pond.species` / `pond.status` / `reading.source` / `alert.level` / `alert.category`）。⚠️ 已記錄 §7.1 警報規則 `temp_low` 與 §5.2 `alert.category` 列舉的歧異，待 T2.4 處理。
- `[ARCH]` 2026-05-06 — 修訂目錄結構（移除外層 `aquawatch/` 包裝）與套件管理工具（鎖定 uv，不維護 `requirements.txt`）；Phase 5/6 部分項目標為「拿到面試後執行」，T6.4 部署提前至 W3 末。
- `[chore]` 2026-05-06 — Initial project skeleton（T1.1 完成）。
