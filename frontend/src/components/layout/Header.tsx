import { cn } from "@/lib/cn";

/**
 * Sticky top navigation。永久存在於所有 Dashboard pages（T3.3+ 路由化後仍 mount 在 root）。
 *
 * 結構：Logo · Pond tabs · Bell with badge
 *
 * - 高度 64px（D1=B：標準 Linear 56-60 略寬鬆，給 logo+tabs+bell 三元素呼吸感）
 * - Active tab 用 underline only（D2=A：最 Linear，動效克制）
 * - Bell badge 寫死 (2)（D3=A：hero mockup 性質；T3.3 接 store 改動態）
 *
 * 無障礙：active tab 同時用視覺 + `aria-current="page"`。視覺給看得見的人，
 * ARIA 給輔助科技（MODULE.md「Dashboard Layout 規約 / 無障礙原則」）。
 */
interface HeaderProps {
  /** 當前選中的池名（match `pondNames` 其中一個）。 */
  activePondName: string;
  /** 上方 tab 顯示順序。 */
  pondNames: string[];
  /** Bell badge 顯示數字；0 不顯示 badge（T3.3 接 store 後生效，T3.1.2 寫死 2）。 */
  openAlertsCount: number;
}

export function Header({ activePondName, pondNames, openAlertsCount }: HeaderProps) {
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
          href="#"
          className="flex items-center gap-2 text-text-primary font-semibold text-base shrink-0"
        >
          <span aria-hidden="true">🌊</span>
          <span>AquaWatch</span>
        </a>

        <nav className="flex items-center gap-1" aria-label="Pond selection">
          {pondNames.map((name) => {
            const isActive = name === activePondName;
            return (
              <button
                key={name}
                type="button"
                aria-current={isActive ? "page" : undefined}
                className={cn(
                  "h-16 px-4 text-sm transition-colors",
                  // 注意 underline 用 border-b-2 + 等高 -2px 偏移，避免破版
                  "border-b-2",
                  isActive
                    ? "border-accent-primary text-text-primary"
                    : "border-transparent text-text-secondary hover:text-text-primary",
                )}
              >
                {name}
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
                {openAlertsCount}
              </span>
            )}
          </button>
        </div>
      </div>
    </header>
  );
}
