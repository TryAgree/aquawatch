/**
 * MetricChart — 純呈現折線圖（T3.4 Recharts 版本）。
 *
 * 設計（T3.4 強化 #1）：純 presentation 元件，data prop 由上層提供。
 * fetch 邏輯上提到 page 層（Dashboard / PondDetail），單一職責 + 可測 + 可重用。
 *
 * 視覺契約還原 ChartPreviewSvg（T3.1.2 設計參考）：
 * - 4 條 horizontal grid line
 * - DO 圖獨有 critical zone band（< 4.0 mg/L）
 * - 5 個 X 軸時間 ticks（首/末 + 中間 3 個），凌晨 02-06 時段顏色突出
 * - Last point + glow ring + value label + 相對時間
 * - Custom tooltip（深色背景 + design tokens 對齊）
 *
 * Token gate（ADR-0004）：T3.4 點亮 --chart-ph + --chart-temp。
 */
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { ErrorCard } from "@/components/ui/ErrorCard";
import { LoadingCard } from "@/components/ui/LoadingCard";
import { formatRelativeTime } from "@/lib/formatRelativeTime";

// ---------------------------------------------------------------------------
// Metric → 配色 / 單位 / Y 軸 domain
// ---------------------------------------------------------------------------
type Metric = "do" | "ph" | "temp";

const METRIC_STROKE: Record<Metric, string> = {
  do: "var(--chart-do)",
  ph: "var(--chart-ph)",
  temp: "var(--chart-temp)",
};

const METRIC_LABEL: Record<Metric, string> = {
  do: "DO",
  ph: "pH",
  temp: "Temp",
};

const METRIC_UNIT: Record<Metric, string> = {
  do: "mg/L",
  ph: "",
  temp: "°C",
};

const METRIC_Y_DOMAIN: Record<Metric, [number | "auto", number | "auto"]> = {
  do: [0, 12],
  ph: [0, 14],
  temp: ["auto", "auto"],
};

const DAWN_HOUR_RANGE = { start: 2, end: 6 } as const;
const CRITICAL_DO_THRESHOLD = 4.0;

// ---------------------------------------------------------------------------
// Props
// ---------------------------------------------------------------------------
export interface MetricChartDataPoint {
  /** ISO 8601 datetime（含時區，後端 ReadDatetime 保證）。 */
  measured_at: string;
  value: number;
}

interface MetricChartProps {
  data: MetricChartDataPoint[];
  metric: Metric;
  /** 預設 220。 */
  height?: number;
  /** 紅色 critical zone band；僅 DO 預設 true。 */
  showCriticalZone?: boolean;
  /** 由上層控制 loading；true 時顯示 LoadingCard 取代圖表 */
  isLoading?: boolean;
  /** 由上層控制 error；非 null 顯示 ErrorCard 取代圖表 */
  error?: string | null;
}

// ---------------------------------------------------------------------------
// Custom Tooltip（強化 #2：對齊 design tokens，避免 Recharts 預設白底破版）
// ---------------------------------------------------------------------------
interface TooltipPayload {
  value: number;
  payload: { measured_at: string };
}
interface TooltipProps {
  active?: boolean;
  payload?: TooltipPayload[];
  unit: string;
}

function CustomTooltip({ active, payload, unit }: TooltipProps) {
  if (!active || !payload || payload.length === 0) return null;
  const point = payload[0];
  if (!point) return null;
  const time = new Date(point.payload.measured_at);
  const timeText = `${String(time.getHours()).padStart(2, "0")}:${String(time.getMinutes()).padStart(2, "0")}`;
  return (
    <div className="bg-bg-overlay border border-border-default rounded-md px-3 py-2 text-xs">
      <div className="font-mono text-text-tertiary">{timeText}</div>
      <div className="font-mono text-text-primary mt-1">
        {point.value.toFixed(2)}
        {unit && ` ${unit}`}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Custom X-axis tick：凌晨 02-06 顏色突出（架構書 §1 痛點 #1 重點時段）
// ---------------------------------------------------------------------------
interface XTickProps {
  x?: number;
  y?: number;
  payload?: { value: string };
}

function CustomXTick({ x = 0, y = 0, payload }: XTickProps) {
  const value = payload?.value ?? "";
  const time = new Date(value);
  const hour = time.getHours();
  const isDawn = hour >= DAWN_HOUR_RANGE.start && hour < DAWN_HOUR_RANGE.end;
  const label = `${String(hour).padStart(2, "0")}:00`;
  return (
    <text
      x={x}
      y={y + 12}
      fontSize="10"
      fill={isDawn ? "var(--status-warning)" : "var(--text-tertiary)"}
      textAnchor="middle"
      fontFamily="JetBrains Mono, monospace"
    >
      {label}
    </text>
  );
}

// ---------------------------------------------------------------------------
// Last point: glow ring + value + relative time（自繪，蓋在 Recharts 上）
// ---------------------------------------------------------------------------
interface LastPointAnnotationProps {
  point: MetricChartDataPoint;
  metric: Metric;
}

function LastPointAnnotation({ point, metric }: LastPointAnnotationProps) {
  const valueText = `${METRIC_LABEL[metric]} ${point.value.toFixed(2)}`;
  const relText = formatRelativeTime(point.measured_at);
  return (
    <div className="absolute top-2 right-3 text-right pointer-events-none">
      <div className="font-mono text-sm" style={{ color: METRIC_STROKE[metric] }}>
        {valueText}
      </div>
      <div className="font-mono text-[10px] text-text-tertiary mt-0.5">{relText}</div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main component
// ---------------------------------------------------------------------------
export function MetricChart({
  data,
  metric,
  height = 220,
  showCriticalZone,
  isLoading = false,
  error = null,
}: MetricChartProps) {
  // 由上層控制 loading / error 顯示
  if (isLoading) return <LoadingCard rows={4} />;
  if (error !== null) return <ErrorCard message={error} />;
  if (data.length < 2) {
    return <ErrorCard message="尚無足夠讀數可繪製趨勢（需至少 2 筆）" />;
  }

  // critical zone 預設只 DO 開啟
  const enableCritical = showCriticalZone ?? metric === "do";
  const stroke = METRIC_STROKE[metric];
  const unit = METRIC_UNIT[metric];
  const yDomain = METRIC_Y_DOMAIN[metric];
  const lastPoint = data[data.length - 1];
  // data.length >= 2 已保證 lastPoint 存在；TS noUncheckedIndexedAccess narrow
  if (lastPoint === undefined) return null;

  // X 軸 ticks：取 5 個（首 + 三等分 + 末），讓 dawn 自動命中可能性高
  const tickCount = Math.min(5, data.length);
  const tickIndices = Array.from({ length: tickCount }, (_, i) =>
    Math.round((i * (data.length - 1)) / (tickCount - 1)),
  );
  const xTickValues = tickIndices.map((i) => data[i]?.measured_at).filter((v): v is string => v !== undefined);

  return (
    <div className="relative" style={{ height }}>
      {/* minWidth/minHeight={0}: 抑制 Recharts mount-time warning（ResizeObserver
          首次測量回 -1）。實測仍會偶發 warning，屬上游 cosmetic 行為，
          不影響功能；勿再加 ref + useState 條件渲染來「修」，得不償失。 */}
      <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={0}>
        <LineChart data={data} margin={{ top: 16, right: 24, bottom: 24, left: 8 }}>
          <CartesianGrid stroke="var(--chart-grid)" strokeWidth={1} vertical={false} />
          <XAxis
            dataKey="measured_at"
            ticks={xTickValues}
            tick={(props: unknown) => <CustomXTick {...(props as XTickProps)} />}
            tickLine={{ stroke: "var(--chart-grid)" }}
            axisLine={{ stroke: "var(--chart-grid)" }}
            interval={0}
          />
          <YAxis
            domain={yDomain}
            tick={{ fill: "var(--text-tertiary)", fontSize: 11, fontFamily: "JetBrains Mono, monospace" }}
            tickLine={{ stroke: "var(--chart-grid)" }}
            axisLine={{ stroke: "var(--chart-grid)" }}
            width={36}
          />
          {enableCritical && (
            <ReferenceArea
              y1={0}
              y2={CRITICAL_DO_THRESHOLD}
              fill="rgba(239, 68, 68, 0.06)"
              ifOverflow="visible"
            />
          )}
          <Tooltip
            content={(p: unknown) => <CustomTooltip {...(p as TooltipProps)} unit={unit} />}
            cursor={{ stroke: "var(--border-default)", strokeDasharray: "3 3" }}
          />
          <Line
            type="monotone"
            dataKey="value"
            stroke={stroke}
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            activeDot={{ r: 4, fill: stroke }}
          />
        </LineChart>
      </ResponsiveContainer>
      <LastPointAnnotation point={lastPoint} metric={metric} />
    </div>
  );
}
