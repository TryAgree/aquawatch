/**
 * Alerts (open) Zustand store。
 *
 * 預設只管 open alerts（status=open），resolved 列表由 T3.3 Reports page 另開
 * store；resolve action 走 API call → 成功後從 list 移除。
 *
 * 不做 optimistic update（D4=A YAGNI）：失敗顯示錯誤即可。
 */
import { create } from "zustand";

import { listAlerts, resolveAlert } from "@/api/alerts";
import { ApiError } from "@/api/client";
import type { AlertRead } from "@/types/api";

interface AlertsState {
  openAlerts: AlertRead[];
  isLoading: boolean;
  error: ApiError | null;
  /** load = 空才抓；refresh = 強制抓 */
  loadOpenAlerts: () => Promise<void>;
  refreshAlerts: () => Promise<void>;
  /** 標記 alert 已 resolved，並從本地 list 移除（API 成功後） */
  resolveAlertById: (alertId: number) => Promise<void>;
  clearError: () => void;
}

async function fetchOpenAlerts(set: (partial: Partial<AlertsState>) => void): Promise<void> {
  set({ isLoading: true, error: null });
  try {
    const openAlerts = await listAlerts({ status: "open" });
    set({ openAlerts, isLoading: false });
  } catch (err) {
    const error = err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
    set({ error, isLoading: false });
  }
}

export const useAlertsStore = create<AlertsState>((set, get) => ({
  openAlerts: [],
  isLoading: false,
  error: null,

  loadOpenAlerts: async () => {
    if (get().openAlerts.length > 0) return;
    await fetchOpenAlerts(set);
  },
  refreshAlerts: async () => {
    await fetchOpenAlerts(set);
  },
  resolveAlertById: async (alertId) => {
    set({ error: null });
    try {
      await resolveAlert(alertId);
      // 成功才從 list 移除（不做 optimistic update）
      set({ openAlerts: get().openAlerts.filter((a) => a.id !== alertId) });
    } catch (err) {
      const error = err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
      set({ error });
    }
  },
  clearError: () => {
    set({ error: null });
  },
}));
