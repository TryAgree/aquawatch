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

---

## 正式截圖（T6.4 部署後）

部署到 Render + Vercel 完成後，建議在 production URL 上拍一輪 PNG 取代 SVG。
這樣截圖反映真實線上樣貌（含 cold start 喚醒後的 demo seed）。

### 步驟

1. 等 Step 1 + Step 2 + Step 3（README §Deployment）三步驗證通過
2. 喚醒 Render service（先打一次 `/api/v1/health` 確保非 sleep 狀態）
3. 打開 production URL（**不是 localhost**）：
   - `https://<your>.vercel.app/dashboard`
   - `https://<your>.vercel.app/pond/1?range=24h`
   - `https://<your>.vercel.app/alerts?status=open`
   - `https://<your>.vercel.app/showcase`
4. Chrome DevTools 切 1440×900 viewport（responsive mode）
5. 各頁面拍全頁 PNG（Cmd/Ctrl + Shift + P → "Capture full size screenshot"）
6. 命名嚴格對齊上方表格：`01-dashboard.png` 等
7. 取代 `frontend/screenshots/0X-*.svg`（同名 .svg 可保留作 fallback 或刪除）
8. **主 README 內圖片副檔名**從 `.svg` 改 `.png`：
   ```bash
   sed -i 's|frontend/screenshots/0\([1-4]\)-\(.*\).svg|frontend/screenshots/0\1-\2.png|g' README.md
   ```
9. commit：`docs: add real screenshots replacing svg placeholders`
