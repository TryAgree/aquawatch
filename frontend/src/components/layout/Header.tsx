import { cn } from "@/lib/cn";

/**
 * Sticky top navigation。永久存在於所有 Dashboard pages。
 *
 * T3.3 升級：tabs 接 `{ id, name }` 形態，點擊呼叫 `onSelectPond(id)` 由
 * 呼叫端（Dashboard）控制 URL/store 同步。Bell badge 數字 > 9 顯示 "9+"。
 *
 * 無障礙：active tab `aria-current="page"`；bell button 帶 aria-label
 * "Notifications (N open)"。
 */
export interface HeaderTab {
  id: number;
  name: string;
}

interface HeaderProps {
  /** Tabs 顯示順序（id 用於 callback）。 */
  ponds: HeaderTab[];
  /** 當前 active pond id；無則所有 tab inactive。 */
  activePondId: number | null;
  /** Bell badge 數字；>9 顯示 "9+"，0 不顯示。 */
  openAlertsCount: number;
  /** Tab 點擊。 */
  onSelectPond: (pondId: number) => void;
}

function formatBadge(count: number): string {
  return count > 9 ? "9+" : String(count);
}

export function Header({ ponds, activePondId, openAlertsCount, onSelectPond }: HeaderProps) {
  return (
    <header
      className={cn(
        "sticky top-0 z-10",
        "bg-bg-elevated/80 backdrop-blur-sm",
        "border-b border-border-subtle",
      )}
    >
      <div className="max-w-[1440px] mx-auto px-8 lg:px-12 h-16 flex items-center gap-8">
        {/* TODO(T3.5): replace 🌊 emoji with SVG logo */}
        <a
          href="/dashboard"
          className="flex items-center gap-2 text-text-primary font-semibold text-base shrink-0"
        >
          <span aria-hidden="true">🌊</span>
          <span>AquaWatch</span>
        </a>

        <nav className="flex items-center gap-1" aria-label="Pond selection">
          {ponds.map((p) => {
            const isActive = p.id === activePondId;
            return (
              <button
                key={p.id}
                type="button"
                aria-current={isActive ? "page" : undefined}
                onClick={() => {
                  onSelectPond(p.id);
                }}
                className={cn(
                  "h-16 px-4 text-sm transition-colors",
                  "border-b-2",
                  isActive
                    ? "border-accent-primary text-text-primary"
                    : "border-transparent text-text-secondary hover:text-text-primary",
                )}
              >
                {p.name}
              </button>
            );
          })}
        </nav>

        <div className="ml-auto flex items-center">
          <button
            type="button"
            aria-label={`Notifications (${String(openAlertsCount)} open)`}
            className="relative p-2 text-text-secondary hover:text-text-primary transition-colors"
          >
            <span aria-hidden="true" className="text-lg">
              🔔
            </span>
            {openAlertsCount > 0 && (
              <span
                aria-hidden="true"
                className={cn(
                  "absolute top-0.5 right-0.5",
                  "min-w-[16px] h-4 px-1",
                  "bg-status-critical text-text-primary",
                  "text-[10px] font-mono leading-4 text-center",
                  "rounded-full",
                )}
              >
                {formatBadge(openAlertsCount)}
              </span>
            )}
          </button>
        </div>
      </div>
    </header>
  );
}
