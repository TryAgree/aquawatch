/**
 * ChartPreviewSvg — 純 SVG 折線圖元件，無資料 fetch。
 *
 * T3.1.2 抽出（hero 與 spec showcase 兩處共用，零視覺漂移）。
 * T3.3 升級：accept `data` prop 接真讀數；無 prop 時 fallback 到 demo data
 * 讓 design system showcase 仍維持原本範例視覺。
 *
 * T3.4 將內部 hand-rolled SVG 換成 Recharts <MetricChart>，prop 介面零改動。
 */

/**
 * Showcase 用的 demo 24h DO 趨勢。Dashboard 元件不該讀此常數，
 * 應透過 MetricChart 走真實 readings。
 */
const DEMO_DATA: readonly number[] = [
  7.6, 7.4, 7.2, 7.0, 6.9, 6.8, 6.9, 7.1, 7.4, 7.8, 8.1, 8.3, 8.4, 8.3, 8.0, 7.5, 6.9, 6.4, 6.0,
  5.9, 5.8, 5.7, 5.78, 5.83,
];

export interface ChartPreviewSvgProps {
  /** 預設 600；hero / Dashboard 用 "100%" 撐滿 Card。 */
  width?: number | "100%";
  /** 預設 220（含 X label）。SVG viewBox 高度固定 220，width="100%" 時自動 scale。 */
  height?: number;
  /** 圖表下方圖例。spec=true，hero/dashboard=false（card 標題已說明）。 */
  showLegend?: boolean;
  /** 紅色 critical zone band（DO < 4.0）。預設 true。 */
  showCriticalZone?: boolean;
  /** 折線資料；省略時用 DEMO_DATA（design system showcase 用）。 */
  data?: number[];
  /** 最後一點旁顯示的數值文字；省略時自動用 `DO {last.toFixed(2)}`。 */
  lastValueText?: string;
  /** 最後一點下方顯示的相對時間（剛剛 / N 分鐘前）。省略時不顯示。 */
  lastTimeText?: string;
}

export function ChartPreviewSvg({
  width = 600,
  height = 220,
  showLegend = true,
  showCriticalZone = true,
  data,
  lastValueText,
  lastTimeText,
}: ChartPreviewSvgProps) {
  const series = data && data.length >= 2 ? data : DEMO_DATA;
  const xLeft = 40;
  const xRight = 540;
  const yTop = 16;
  const yBottom = 176;
  const yMax = 12;
  const xStep = (xRight - xLeft) / (series.length - 1);
  const yPx = (v: number) => yBottom - (v / yMax) * (yBottom - yTop);
  const xPx = (i: number) => xLeft + i * xStep;
  const path = series
    .map((v, i) => `${i === 0 ? "M" : "L"}${xPx(i).toFixed(1)},${yPx(v).toFixed(1)}`)
    .join(" ");
  const lastIdx = series.length - 1;
  const lastValue = series[lastIdx] ?? 0;
  const lastX = xPx(lastIdx);
  const lastY = yPx(lastValue);
  const criticalY = yPx(4);

  const yGridValues = [0, 4, 8, 12];
  const xTicks = [0, 6, 12, 18, lastIdx] as const;
  const dawnHighlightHour = 6;
  const valueText = lastValueText ?? `DO ${lastValue.toFixed(2)}`;

  return (
    <>
      <svg
        width={width}
        height={typeof width === "number" ? height : undefined}
        viewBox="0 0 600 220"
        role="img"
        aria-label="DO 24h trend chart"
        className="overflow-visible"
        preserveAspectRatio="none"
      >
        {showCriticalZone && (
          <rect
            x={xLeft}
            y={criticalY}
            width={xRight - xLeft}
            height={yBottom - criticalY}
            fill="rgba(239, 68, 68, 0.06)"
          />
        )}
        {yGridValues.map((v) => (
          <g key={v}>
            <line
              x1={xLeft}
              x2={xRight}
              y1={yPx(v)}
              y2={yPx(v)}
              stroke="var(--chart-grid)"
              strokeWidth="1"
            />
            <text
              x={xLeft - 8}
              y={yPx(v) + 4}
              fontSize="11"
              fill="var(--text-tertiary)"
              textAnchor="end"
              fontFamily="JetBrains Mono, monospace"
            >
              {v}
            </text>
          </g>
        ))}
        <text
          x={xLeft - 8}
          y={yTop - 4}
          fontSize="10"
          fill="var(--text-tertiary)"
          textAnchor="end"
          fontFamily="JetBrains Mono, monospace"
        >
          mg/L
        </text>
        <path d={path} stroke="var(--chart-do)" strokeWidth="2" fill="none" />
        <circle cx={lastX} cy={lastY} r="3.5" fill="var(--chart-do)" />
        <line
          x1={lastX}
          x2={lastX + 12}
          y1={lastY}
          y2={lastY}
          stroke="var(--chart-do)"
          strokeWidth="1"
        />
        <text
          x={lastX + 16}
          y={lastY + 4}
          fontSize="12"
          fill="var(--chart-do)"
          fontFamily="JetBrains Mono, monospace"
        >
          {valueText}
        </text>
        {/* T3.3 強化 3：相對時間 label —— 讓使用者「看到」polling 在活著 */}
        {lastTimeText !== undefined && (
          <text
            x={lastX + 16}
            y={lastY + 18}
            fontSize="10"
            fill="var(--text-tertiary)"
            fontFamily="JetBrains Mono, monospace"
          >
            {lastTimeText}
          </text>
        )}
        {xTicks.map((h, i) => {
          const labelHour = i === xTicks.length - 1 ? 24 : h;
          const isDawn = h === dawnHighlightHour;
          // 取對應 data index：最後一筆 / 否則照 hour 索引（hour 對齊 24h 24 點 series）
          // 若實際 series 長度 != 24，把 tick 放在最近的 index（floor proportional）
          const dataIndex =
            i === xTicks.length - 1 ? lastIdx : Math.min(Math.floor((h * lastIdx) / 23), lastIdx);
          return (
            <g key={h}>
              <line
                x1={xPx(dataIndex)}
                x2={xPx(dataIndex)}
                y1={yBottom}
                y2={yBottom + 4}
                stroke="var(--chart-grid)"
                strokeWidth="1"
              />
              <text
                x={xPx(dataIndex)}
                y={yBottom + 18}
                fontSize="10"
                fill={isDawn ? "var(--status-warning)" : "var(--text-tertiary)"}
                textAnchor="middle"
                fontFamily="JetBrains Mono, monospace"
              >
                {labelHour.toString().padStart(2, "0")}
              </text>
            </g>
          );
        })}
        <text
          x={xRight + 8}
          y={yBottom + 18}
          fontSize="10"
          fill="var(--text-tertiary)"
          textAnchor="start"
          fontFamily="JetBrains Mono, monospace"
        >
          hour
        </text>
      </svg>
      {showLegend && (
        <div className="mt-3 flex items-center gap-4 text-[11px] num text-text-tertiary">
          <span className="flex items-center gap-1.5">
            <span className="inline-block w-3 h-0.5 bg-chart-do" />
            DO (mg/L)
          </span>
          <span className="flex items-center gap-1.5">
            <span
              className="inline-block w-3 h-3 rounded-sm"
              style={{ backgroundColor: "rgba(239, 68, 68, 0.06)" }}
            />
            critical zone (DO &lt; 4.0)
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block w-2 h-2 rounded-full bg-status-warning" />
            dawn 02-06 (§1 痛點 #1 重點時段)
          </span>
          <span className="ml-auto">// TODO(T3.4): replace with Recharts impl</span>
        </div>
      )}
    </>
  );
}
