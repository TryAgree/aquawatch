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
 */
interface LoadingCardProps {
  /** 顯示幾條 skeleton bar；預設 3。 */
  rows?: number;
  className?: string;
}

export function LoadingCard({ rows = 3, className }: LoadingCardProps) {
  return (
    <Card className={cn("animate-pulse", className)}>
      <div className="space-y-3">
        {/* Header bar：模擬池名 + 物種 */}
        <div className="h-4 bg-bg-overlay rounded-md w-1/2" />
        <div className="h-3 bg-bg-overlay rounded-md w-1/3 opacity-60" />
        {/* 主數值 bar：粗 + xl 圓角，與 PondCard DO 大數字位置呼應 */}
        <div className="h-8 bg-bg-overlay rounded-xl w-2/3" />
        {/* 額外 metric 列 */}
        {Array.from({ length: Math.max(0, rows - 1) }).map((_, i) => (
          <div key={i} className="h-3 bg-bg-overlay rounded-md w-full opacity-40" />
        ))}
      </div>
    </Card>
  );
}
