/**
 * DropSparkline — 60×20 mini SVG 趨勢圖。
 *
 * T3.1.1-A2：從 App.tsx inline 抽出 + 加 level prop。
 * 三個 level 對應 PondCard 三個狀態，配色走 token：
 *
 * | level    | stroke              | glow                       |
 * |----------|---------------------|----------------------------|
 * | normal   | --accent-primary    | --accent-glow              |
 * | warning  | --status-warning    | --status-warning-glow      |
 * | critical | --status-critical   | --status-critical-glow     |
 *
 * 設計理由：sparkline 是 Card 的標配視覺元素（不是 critical 限定）。三張 Card
 * 都掛 sparkline，token 用法在 design system 內形成「stroke + glow 對」的對稱
 * 模式 — `--*-glow` token 因此皆有 ≥ 2 處使用（patterns showcase + card 內），
 * 滿足 MODULE.md「Token 必有兩處使用」健康度規則。
 */

interface DropSparklineProps {
  /** 8 個資料點，自動 normalize 到 viewBox 高度。 */
  data: number[];
  level: "normal" | "warning" | "critical";
  /** 預設 60。 */
  width?: number;
  /** 預設 20。 */
  height?: number;
  /** 無障礙描述。預設依 level 自動產生。 */
  ariaLabel?: string;
}

const STROKE_BY_LEVEL: Record<DropSparklineProps["level"], string> = {
  normal: "var(--accent-primary)",
  warning: "var(--status-warning)",
  critical: "var(--status-critical)",
};

const GLOW_BY_LEVEL: Record<DropSparklineProps["level"], string> = {
  normal: "var(--accent-glow)",
  warning: "var(--status-warning-glow)",
  critical: "var(--status-critical-glow)",
};

const DEFAULT_LABEL: Record<DropSparklineProps["level"], string> = {
  normal: "DO stable trend mini chart",
  warning: "DO declining warning mini chart",
  critical: "DO critical drop mini chart",
};

export function DropSparkline({
  data,
  level,
  width = 60,
  height = 20,
  ariaLabel,
}: DropSparklineProps) {
  if (data.length < 2) {
    // 至少需 2 點才能畫線；少於 2 點不渲染避免 NaN path。
    return null;
  }

  // Normalize：把 data values 對應到 SVG y 座標（y 翻轉，0=高 value=top）。
  const min = Math.min(...data);
  const max = Math.max(...data);
  // 避免 max == min 時除零（恆定值畫水平線於中央）
  const range = max - min || 1;
  const padY = 2; // 上下留 2px 避免線壓邊
  const yOf = (v: number) => height - padY - ((v - min) / range) * (height - padY * 2);
  const xStep = width / (data.length - 1);

  const path = data
    .map((v, i) => `${i === 0 ? "M" : "L"}${(i * xStep).toFixed(1)},${yOf(v).toFixed(1)}`)
    .join(" ");

  const lastX = (data.length - 1) * xStep;
  const lastV = data[data.length - 1];
  // data.length >= 2 已保證 lastV 存在；TS noUncheckedIndexedAccess 需顯式處理。
  if (lastV === undefined) return null;
  const lastY = yOf(lastV);

  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${String(width)} ${String(height)}`}
      role="img"
      aria-label={ariaLabel ?? DEFAULT_LABEL[level]}
      className="overflow-visible"
    >
      <path d={path} stroke={STROKE_BY_LEVEL[level]} strokeWidth="1.5" fill="none" />
      {/* End-point dot + outer glow ring：glow token 在此點亮 */}
      <circle
        cx={lastX}
        cy={lastY}
        r="4"
        fill="none"
        stroke={GLOW_BY_LEVEL[level]}
        strokeOpacity="0.4"
      />
      <circle cx={lastX} cy={lastY} r="2" fill={STROKE_BY_LEVEL[level]} />
    </svg>
  );
}
