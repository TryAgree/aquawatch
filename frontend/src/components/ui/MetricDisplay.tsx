import { cn } from "@/lib/cn";

/**
 * 大數值即時顯示（PondDetail 上半區）。
 *
 * 設計：value 大字 + label 小字 + 單位 + 趨勢箭頭。
 * 配色由 metric/level 對應，與 PondCard 內 metric 色彩語意對齊但尺寸更大。
 */

type Trend = "rising" | "falling" | "stable";

interface MetricDisplayProps {
  label: string;
  value: number | null;
  unit?: string;
  /** 數字色：normal/warning/critical 或 chart-* token；預設 text-primary */
  color?: string;
  trend?: Trend | null;
}

const TREND_ARROW: Record<Trend, string> = {
  rising: "↑",
  falling: "↓",
  stable: "→",
};

const TREND_LABEL: Record<Trend, string> = {
  rising: "rising",
  falling: "falling",
  stable: "stable",
};

export function MetricDisplay({ label, value, unit, color, trend = null }: MetricDisplayProps) {
  return (
    <div className="space-y-1">
      <div className="text-xs uppercase tracking-wider text-text-tertiary">{label}</div>
      <div className="flex items-baseline gap-2">
        <span
          className={cn("text-4xl num font-semibold", !color && "text-text-primary")}
          style={color !== undefined ? { color } : undefined}
        >
          {value !== null ? value.toFixed(2) : "--"}
        </span>
        {unit !== undefined && unit !== "" && (
          <span className="text-sm num text-text-tertiary">{unit}</span>
        )}
        {trend !== null && (
          <span className="text-xs num text-text-secondary">
            {TREND_ARROW[trend]} {TREND_LABEL[trend]}
          </span>
        )}
      </div>
    </div>
  );
}
