# ADR-0004: Token Health Audit Baseline (T3.1.1-A2)

- **狀態**：Accepted
- **日期**：2026-05-08
- **決策者**：阿恩
- **參考**：
  - `frontend/MODULE.md` §1 Token 健康度規則
  - 阿恩第三輪 review 反饋（T3.1.1-A2）
  - 對應 commit：T3.1.1-A2 sparkline pattern + token health rule compliance

---

## 背景（Context）

T3.1.1-A2 review 揭示 design system 的 token 健康度規則（MODULE.md §1）需要可驗證的 baseline。
阿恩抓到 `--status-warning-glow` 加入時聲稱在 sparkline outer ring 對 warning card 套用，
但 warning card 並未掛 sparkline——成為 orphan token，違反「必有兩處使用」規則。

「Token 健康度規則建立的同時範例違規，比沒這條規則還糟——這是 design system 制度誠信問題。」

---

## 決策（Decision）

1. **建立 token audit baseline 表**（見下），記錄每個 token 的使用點與達標狀態。
2. **接受 4 組暫時單點 token**（contract 預留 + showcase 即第一處）：
   - `--chart-ph` / `--chart-temp`（T3.4 Recharts 點亮）
   - `--radius-xl`（T3.3 modal/dialog 點亮）
   - `--space-*`（8 個，T3.3 layout 點亮）
3. **T3.3 / T3.4 完工檢查清單必含 re-audit**（見 `CLAUDE.md` §8 reminder）。
4. **任何 task 完成時若新增 token，必須一併更新此 audit 表**。
5. **暫時單點 token 上限：任何時刻不得超過 5 個**。超過則代表 design system 過度超前實作，
   應審視是否回收。

---

## 後果（Consequences）

- T3.3 完成後重做 audit，預期 `--radius-xl`、`--space-*` 升至雙點以上
- T3.4 完成後重做 audit，預期 `--chart-ph`、`--chart-temp` 升至雙點以上
- 若任何階段 audit 失敗（暫時單點 > 5 或既有 token 降為單點），須在當期 task 內補足或刪除

---

## Token Audit Baseline (T3.1.1-A2 完成後)

| Token | 使用點 1 | 使用點 2 | 達標 |
|---|---|---|---|
| `--bg-base` | global `body` 底色（globals.css） | `<SparkPatternRow>` 卡片底色 + ElevationScale row | ✅ |
| `--bg-elevated` | `Card` 元件底色 | ColorSwatches / Spacing 等多 Section 內格 | ✅ |
| `--bg-overlay` | `Button.ghost:hover` | RadiusScale 樣本方塊 | ✅ |
| `--border-subtle` | `Card` border | swatches / elevation / footer 多處 border | ✅ |
| `--border-default` | `Button.primary:focus` ring | RadiusScale 樣本 border + ElevationScale row 2 | ✅ |
| `--text-primary` | global body text | swatch label / metric value 多處 | ✅ |
| `--text-secondary` | Header subtitle | TYPE_SPECS Label 樣本 | ✅ |
| `--text-tertiary` | Section subtitle | swatches hex / spacing labels / footer 多處 | ✅ |
| `--accent-primary` | `Button.primary` bg | `<DropSparkline>` normal stroke + SpacingScale bar | ✅ |
| `--accent-glow` | `Button.primary:hover` bg | `<DropSparkline>` normal end-point ring | ✅ |
| `--status-normal` | `<StatusDot>` normal dot | A 池 trend 文字（"↑ rising"） | ✅ |
| `--status-warning` | `<StatusDot>` warning dot + indicator bar + 警示數字 + ChartPreview 凌晨 06 highlight | `<DropSparkline>` warning stroke | ✅ |
| `--status-warning-glow` | `<DropSparkline>` warning end-point ring（B 池） | SparklinePatterns showcase row | ✅ |
| `--status-critical` | `<StatusDot>` critical dot + indicator bar + critical 數字 + status-pulse keyframe + ChartPreview last-point | `<DropSparkline>` critical stroke | ✅ |
| `--status-critical-glow` | `<DropSparkline>` critical end-point ring（C 池） | SparklinePatterns showcase row | ✅ |
| `--chart-do` | ChartPreview line + last-point + legend | T3.4 Recharts MetricChart line+annotation | ✅ |
| `--chart-ph` | ColorSwatches | T3.4 Recharts pH MetricChart (line + last-point label) | ✅ |
| `--chart-temp` | ColorSwatches | T3.4 Recharts Temp MetricChart (line + last-point label) | ✅ |
| `--chart-grid` | ChartPreview horizontal gridlines | ChartPreview X-axis ticks | ✅ |
| `--radius-sm` | SpacingScale bar | ColorSwatches box / ChartPreview legend | ✅ |
| `--radius-md` | swatch wrappers / Card | Button | ✅ |
| `--radius-lg` | `Card` 元件 | indicator bar `rounded-l-lg` | ✅ |
| `--radius-xl` | RadiusScale demo | LoadingCard skeleton bar（T3.3 升級點） | ✅ |
| `--radius-full` | `<StatusDot>` | RadiusScale demo | ✅ |
| `--space-1..16`（8 個） | tokens.css 定義 | T3.3 起 `tailwind.config.js` extend spacing 走 `var(--space-*)` → 全站 `p-/m-/gap-/space-y-` class 真實 read token | ✅ |

**暫時單點計數**：T3.4 後 **0 組**（`--chart-ph` / `--chart-temp` T3.4 Recharts MetricChart 點亮），audit 全綠收官。

---

## T3.3 audit refresh（2026-05-08）

T3.3 完工檢查依本 ADR §gate 重做 audit：

| Token | T3.1.1-A2 baseline | T3.3 升級實作 | 結果 |
|-------|--------------------|---------------|------|
| `--radius-xl` | ⚠️ RadiusScale showcase only | LoadingCard skeleton bar `rounded-xl`（T3.3 D5 阿恩裁示：不動 PondCard 避免視覺漂移） | ✅ |
| `--space-1..16` | ⚠️ tokens.css 定義 only | `tailwind.config.js` extend `spacing: { 1..16: var(--space-N) }` → 全站 `p-/m-/gap-/space-y-` class 直接讀 token，視覺零變化 | ✅ |

剩餘暫時單點：`--chart-ph` / `--chart-temp`（T3.4 Recharts MetricChart 將點亮）。

---

## T3.4 audit refresh（2026-05-08，收官）

T3.4 完工檢查：兩組 chart token 全部點亮。

| Token | T3.3 baseline | T3.4 升級實作 | 結果 |
|-------|--------------|---------------|------|
| `--chart-ph` | ⚠️ ColorSwatches showcase only | Recharts pH MetricChart：`stroke="var(--chart-ph)"` line + last-point label `style.color` | ✅ |
| `--chart-temp` | ⚠️ ColorSwatches showcase only | Recharts Temp MetricChart：`stroke="var(--chart-temp)"` line + last-point label `style.color` | ✅ |

**暫時單點計數**：2 → **0**。本 ADR baseline 完整對齊，audit 表全綠。

**未來 audit gates**：
- 任何後續 task 新增 token 時，依「暫時單點處理流程」（MODULE.md §1）記錄 + 計數
- 上限維持 5 組；超過必須回收或升級

---

## Refs

- `frontend/MODULE.md` §1 Token 健康度規則 + 暫時單點處理流程
- `CLAUDE.md` §8 T3.3 / T3.4 audit reminder
- 觸發背景：阿恩第三輪 review（A-2 不通過）
