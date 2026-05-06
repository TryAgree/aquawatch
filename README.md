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

---

## Changelog

格式：`[type] YYYY-MM-DD — 說明`。`[ARCH]` 代表異動 `ARCHITECTURE.md`。

- `[ARCH]` 2026-05-06 — §5.2 標註所有 enum 欄位的鎖定列舉值（`pond.species` / `pond.status` / `reading.source` / `alert.level` / `alert.category`）。⚠️ 已記錄 §7.1 警報規則 `temp_low` 與 §5.2 `alert.category` 列舉的歧異，待 T2.4 處理。
- `[ARCH]` 2026-05-06 — 修訂目錄結構（移除外層 `aquawatch/` 包裝）與套件管理工具（鎖定 uv，不維護 `requirements.txt`）；Phase 5/6 部分項目標為「拿到面試後執行」，T6.4 部署提前至 W3 末。
- `[chore]` 2026-05-06 — Initial project skeleton（T1.1 完成）。
