# Frontend Screenshots

四張截圖供主 README 與 demo 使用。T3.5 commit 中為 placeholder（佔位 SVG），
正式截圖等阿恩於 T6.4 部署或本機補上。

## 截圖規格（鎖定值）

- **視口**：1440 × 900（標準 desktop demo 解析度）
- **格式**：PNG，命名固定（不可改名，主 README 引用）
- **路徑**：`frontend/screenshots/`

## 拍攝前 checklist

1. backend 跑著（`uv run uvicorn app.main:app --port 8000`）
2. simulator 灌數 24h（`uv run aquasim --pond-id 1 ...` 等）
3. 確認 ≥ 2 alerts 存在（demo seed 自帶；不夠可 simulator 觸發）
4. Chrome DevTools 關閉（清乾淨視覺）
5. 隱藏 sonner toast（截圖時不該有 toast 浮層）

## 四張固定截圖

| 檔名 | 內容 | URL |
|------|------|-----|
| `01-dashboard.png` | 主畫面：Header + 三池卡 + 24h DO 圖 | `/dashboard` |
| `02-pond-detail.png` | 單池詳情：大數值 + 三圖 + alerts + sidebar | `/pond/1?range=24h` |
| `03-alerts-list.png` | 警報全列表：filter bar + 多筆 alerts | `/alerts?status=open` |
| `04-design-system.png` | Design system reference | `/showcase` |

## 補圖流程

1. 啟 backend + frontend dev
2. 按上方表格 URL 依序開
3. Chrome DevTools 切 1440×900 viewport（responsive mode）
4. 截全頁（Cmd/Ctrl + Shift + P → "Capture full size screenshot"）
5. 存為對應檔名取代本目錄的 placeholder
6. 確認主 README 章節「Screenshots」連結正確
