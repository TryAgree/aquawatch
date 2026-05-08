import { Link } from "react-router-dom";

import { Card } from "@/components/ui/Card";
import { LogoMark } from "@/components/ui/Logo";

/**
 * 404 fallback page（T3.5）。
 * 使用 design system 元素，避免黑底純文字突兀。
 */
export function NotFoundPage() {
  return (
    <div className="min-h-screen">
      <header className="bg-bg-elevated/80 backdrop-blur-sm border-b border-border-subtle">
        <div className="max-w-[1440px] mx-auto px-4 sm:px-8 lg:px-12 h-16 flex items-center gap-2">
          <Link
            to="/dashboard"
            className="flex items-center gap-2 text-text-primary font-semibold text-base"
          >
            <LogoMark />
            <span>AquaWatch</span>
          </Link>
        </div>
      </header>
      <main className="max-w-[640px] mx-auto px-4 sm:px-8 py-16">
        <Card>
          <div className="text-center space-y-4">
            <div className="text-6xl num font-semibold text-text-primary">404</div>
            <div className="text-lg text-text-secondary">池子游走了</div>
            <div className="text-xs text-text-tertiary num">
              the requested route was not found.
            </div>
            <div className="pt-4">
              <Link
                to="/dashboard"
                className="inline-block px-4 py-2 text-sm bg-accent-primary text-bg-base rounded-md hover:opacity-90 transition-opacity"
              >
                ← 返回 Dashboard
              </Link>
            </div>
          </div>
        </Card>
      </main>
    </div>
  );
}
