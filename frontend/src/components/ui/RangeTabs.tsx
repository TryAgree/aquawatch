import { cn } from "@/lib/cn";

/**
 * 時間範圍切換 tabs（1h / 24h / 7d）。
 *
 * 視覺與 Header tabs 對齊（border-b-2 active state，`aria-current="page"` 無障礙）。
 * URL 同步由呼叫端處理（pages 走 ?range= searchParams，T3.4 強化模式）。
 */
export type RangeValue = "1h" | "24h" | "7d";

interface RangeTabsProps {
  value: RangeValue;
  onChange: (next: RangeValue) => void;
}

const OPTIONS: RangeValue[] = ["1h", "24h", "7d"];

export function RangeTabs({ value, onChange }: RangeTabsProps) {
  return (
    <div
      className="inline-flex items-center gap-1 border-b border-border-subtle"
      role="tablist"
      aria-label="Time range"
    >
      {OPTIONS.map((opt) => {
        const isActive = opt === value;
        return (
          <button
            key={opt}
            type="button"
            role="tab"
            aria-current={isActive ? "page" : undefined}
            aria-selected={isActive}
            onClick={() => {
              onChange(opt);
            }}
            className={cn(
              "px-4 py-2 text-sm transition-colors",
              "border-b-2 -mb-px",
              isActive
                ? "border-accent-primary text-text-primary"
                : "border-transparent text-text-secondary hover:text-text-primary",
            )}
          >
            {opt}
          </button>
        );
      })}
    </div>
  );
}
