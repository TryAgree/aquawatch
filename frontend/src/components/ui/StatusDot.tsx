import { cn } from "@/lib/cn";

type StatusLevel = "normal" | "warning" | "critical";

interface StatusDotProps {
  level: StatusLevel;
  /** critical 時是否套用 alert-pulse 光暈動畫 */
  pulse?: boolean;
  className?: string;
}

/**
 * 圓點狀態指示器：normal=綠 / warning=黃 / critical=紅。
 *
 * critical + pulse=true：套用 status-pulse 小範圍光暈（4px 紅環擴散，
 * T3.1.1-A 修正版：避免整張 Card pulse 造成訊號疲勞，pulse 收斂到 dot 上）。
 */
export function StatusDot({ level, pulse = false, className }: StatusDotProps) {
  const colorClass =
    level === "normal"
      ? "bg-status-normal"
      : level === "warning"
        ? "bg-status-warning"
        : "bg-status-critical";

  return (
    <span
      role="status"
      aria-label={`status ${level}`}
      className={cn(
        "inline-block w-2.5 h-2.5 rounded-full",
        colorClass,
        level === "critical" && pulse && "animate-status-pulse",
        className,
      )}
    />
  );
}
