import type { ReactNode } from "react";

import { useNewAlertsToast } from "@/hooks/useNewAlertsToast";

/**
 * AppShell：路由 root layout（T3.5）。
 *
 * 職責：mount 全域 hook（如 useNewAlertsToast 訂閱 alerts store），
 * 讓 toast 通知不依賴特定 page mount。Toaster 由 main.tsx 另掛。
 */
export function AppShell({ children }: { children: ReactNode }) {
  useNewAlertsToast();
  return <>{children}</>;
}
