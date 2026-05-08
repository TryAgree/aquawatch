import { Link } from "react-router-dom";

import { LogoMark } from "@/components/ui/Logo";
import { cn } from "@/lib/cn";

/**
 * Sticky top navigation。永久存在於所有 Dashboard pages。
 *
 * T3.5 升級：
 * - LogoMark SVG 取代 🌊 emoji（D3=A 簡單浪線）
 * - 加「警報」link → /alerts，與池 tabs 並列但獨立 navigation
 * - Mobile (<md) 池 tabs 改 dropdown menu（D4=B：native <details>/<summary>）
 *
 * 無障礙：active tab `aria-current="page"`；bell button 帶 aria-label
 * "Notifications (N open)"；dropdown 用 native details 自帶鍵盤展開。
 */
export interface HeaderTab {
  id: number;
  name: string;
}

interface HeaderProps {
  ponds: HeaderTab[];
  activePondId: number | null;
  openAlertsCount: number;
  onSelectPond: (pondId: number) => void;
  /** 當前頁面是 /alerts 時為 true（用來高亮警報 link）。 */
  alertsActive?: boolean;
}

function formatBadge(count: number): string {
  return count > 9 ? "9+" : String(count);
}

const TAB_BASE = "h-16 px-4 text-sm transition-colors border-b-2";
const TAB_INACTIVE = "border-transparent text-text-secondary hover:text-text-primary";
const TAB_ACTIVE = "border-accent-primary text-text-primary";

export function Header({
  ponds,
  activePondId,
  openAlertsCount,
  onSelectPond,
  alertsActive = false,
}: HeaderProps) {
  const activeName = ponds.find((p) => p.id === activePondId)?.name ?? "選池";

  return (
    <header
      className={cn(
        "sticky top-0 z-10",
        "bg-bg-elevated/80 backdrop-blur-sm",
        "border-b border-border-subtle",
      )}
    >
      <div className="max-w-[1440px] mx-auto px-4 sm:px-8 lg:px-12 h-16 flex items-center gap-4 sm:gap-6">
        <Link
          to="/dashboard"
          className="flex items-center gap-2 text-text-primary font-semibold text-base shrink-0"
          aria-label="AquaWatch 首頁"
        >
          <LogoMark />
          <span>AquaWatch</span>
        </Link>

        {/* Desktop tabs（md 以上） */}
        <nav
          className="hidden md:flex items-center gap-1"
          aria-label="Pond selection"
        >
          {ponds.map((p) => {
            const isActive = !alertsActive && p.id === activePondId;
            return (
              <button
                key={p.id}
                type="button"
                aria-current={isActive ? "page" : undefined}
                onClick={() => {
                  onSelectPond(p.id);
                }}
                className={cn(TAB_BASE, isActive ? TAB_ACTIVE : TAB_INACTIVE)}
              >
                {p.name}
              </button>
            );
          })}
          <Link
            to="/alerts"
            aria-current={alertsActive ? "page" : undefined}
            className={cn(
              TAB_BASE,
              "flex items-center",
              alertsActive ? TAB_ACTIVE : TAB_INACTIVE,
            )}
          >
            警報
          </Link>
        </nav>

        {/* Mobile dropdown（< md） */}
        <details className="group relative md:hidden">
          <summary
            className={cn(
              "list-none [&::-webkit-details-marker]:hidden",
              "flex items-center gap-1 cursor-pointer select-none",
              "px-3 py-2 text-sm text-text-primary",
              "rounded-md hover:bg-bg-overlay transition-colors",
            )}
            aria-label="切換池或前往警報"
          >
            <span>{alertsActive ? "警報" : activeName}</span>
            <svg
              className="w-3 h-3 transition-transform group-open:rotate-180"
              viewBox="0 0 12 12"
              aria-hidden="true"
            >
              <path
                d="M3 4.5 L 6 7.5 L 9 4.5"
                stroke="currentColor"
                strokeWidth="1.5"
                fill="none"
                strokeLinecap="round"
              />
            </svg>
          </summary>
          <ul
            className={cn(
              "absolute left-0 top-full mt-1 z-20",
              "min-w-[160px] py-1",
              "bg-bg-overlay border border-border-default rounded-md",
            )}
            role="menu"
          >
            {ponds.map((p) => {
              const isActive = !alertsActive && p.id === activePondId;
              return (
                <li key={p.id} role="none">
                  <button
                    type="button"
                    role="menuitem"
                    aria-current={isActive ? "page" : undefined}
                    onClick={() => {
                      onSelectPond(p.id);
                    }}
                    className={cn(
                      "w-full text-left px-4 py-2 text-sm transition-colors",
                      isActive
                        ? "text-accent-primary"
                        : "text-text-primary hover:bg-bg-elevated",
                    )}
                  >
                    {p.name}
                  </button>
                </li>
              );
            })}
            <li role="none" className="border-t border-border-subtle mt-1 pt-1">
              <Link
                to="/alerts"
                role="menuitem"
                aria-current={alertsActive ? "page" : undefined}
                className={cn(
                  "block px-4 py-2 text-sm transition-colors",
                  alertsActive ? "text-accent-primary" : "text-text-primary hover:bg-bg-elevated",
                )}
              >
                警報
              </Link>
            </li>
          </ul>
        </details>

        <div className="ml-auto flex items-center">
          <Link
            to="/alerts"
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
          </Link>
        </div>
      </div>
    </header>
  );
}
