import { Card } from "@/components/ui/Card";
import { cn } from "@/lib/cn";

/**
 * Loading skeleton 占位卡。中性灰呼吸感，與 alert 系的 status-pulse 不同語意。
 *
 * MODULE.md §3 例外：loading skeleton 可用 Tailwind 內建 `animate-pulse`（中性
 * 灰色語境，非警示）。
 *
 * `rounded-xl` 用於 skeleton bar：T3.3 token audit 升級點之一
 * （ADR-0004：--radius-xl 由 RadiusScale 單點 → +LoadingCard skeleton 雙點）。
 *
 * T3.5 加 variant：`pondCard` 模擬真實 PondCard 結構（左 indicator + dot +
 * 標題 + 大數字 + sparkline + alert metadata），避免 layout shift。
 */
type LoadingCardVariant = "default" | "pondCard" | "chart";

interface LoadingCardProps {
  rows?: number;
  className?: string;
  variant?: LoadingCardVariant;
}

export function LoadingCard({ rows = 3, className, variant = "default" }: LoadingCardProps) {
  if (variant === "pondCard") {
    return (
      <Card className={cn("relative animate-pulse", className)}>
        {/* 左側 indicator bar 占位 */}
        <div className="absolute left-0 top-0 bottom-0 w-[2px] rounded-l-lg bg-bg-overlay" />
        {/* dot + 池名 */}
        <div className="flex items-center gap-2 mb-1">
          <div className="w-2.5 h-2.5 rounded-full bg-bg-overlay" />
          <div className="h-4 bg-bg-overlay rounded-md w-20" />
        </div>
        {/* 物種 */}
        <div className="h-3 bg-bg-overlay rounded-md w-32 opacity-60 mb-4" />
        {/* DO 大數字塊 */}
        <div className="mb-4">
          <div className="h-3 bg-bg-overlay rounded-md w-16 opacity-60 mb-1" />
          <div className="h-8 bg-bg-overlay rounded-xl w-28 mb-2" />
          {/* sparkline 占位 */}
          <div className="h-5 bg-bg-overlay rounded-md w-full opacity-50" />
        </div>
        {/* pH / Temp 兩欄 */}
        <div className="grid grid-cols-2 gap-3 mb-3">
          <div>
            <div className="h-3 bg-bg-overlay rounded-md w-8 opacity-60 mb-1" />
            <div className="h-3 bg-bg-overlay rounded-md w-12" />
          </div>
          <div>
            <div className="h-3 bg-bg-overlay rounded-md w-10 opacity-60 mb-1" />
            <div className="h-3 bg-bg-overlay rounded-md w-12" />
          </div>
        </div>
      </Card>
    );
  }

  if (variant === "chart") {
    return (
      <Card className={cn("animate-pulse", className)}>
        <div className="h-3 bg-bg-overlay rounded-md w-24 opacity-60 mb-4" />
        <div className="h-[200px] bg-bg-overlay rounded-xl" />
      </Card>
    );
  }

  return (
    <Card className={cn("animate-pulse", className)}>
      <div className="space-y-3">
        <div className="h-4 bg-bg-overlay rounded-md w-1/2" />
        <div className="h-3 bg-bg-overlay rounded-md w-1/3 opacity-60" />
        <div className="h-8 bg-bg-overlay rounded-xl w-2/3" />
        {Array.from({ length: Math.max(0, rows - 1) }).map((_, i) => (
          <div key={i} className="h-3 bg-bg-overlay rounded-md w-full opacity-40" />
        ))}
      </div>
    </Card>
  );
}
