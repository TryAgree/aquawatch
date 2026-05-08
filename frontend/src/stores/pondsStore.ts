/**
 * Ponds 列表 + 當前 active pond 的 Zustand store。
 *
 * Action 命名動作導向（D3=B）：load 在 ponds 為空時 fetch；refresh 強制重抓。
 * Cache 策略 D4=A：不 cache，每次 load/refresh 都打 API（YAGNI；T3.3 dashboard
 * 自然會在 mount + manual refresh 時觸發）。
 */
import { create } from "zustand";

import { listPonds } from "@/api/ponds";
import { ApiError } from "@/api/client";
import type { PondRead } from "@/types/api";

interface PondsState {
  ponds: PondRead[];
  activePondId: number | null;
  isLoading: boolean;
  error: ApiError | null;
  /** 若 ponds 為空才 fetch；已有資料直接 noop（避免重抓首屏） */
  loadPonds: () => Promise<void>;
  /** 強制重新 fetch（manual refresh 按鈕 / pond CRUD 後同步） */
  refreshPonds: () => Promise<void>;
  /** 切換 active pond；若 id 不在 ponds 內仍接受（呼叫端責任） */
  selectPond: (pondId: number | null) => void;
  clearError: () => void;
}

async function fetchPonds(set: (partial: Partial<PondsState>) => void): Promise<void> {
  set({ isLoading: true, error: null });
  try {
    const ponds = await listPonds();
    set({ ponds, isLoading: false });
  } catch (err) {
    const error = err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
    set({ error, isLoading: false });
  }
}

export const usePondsStore = create<PondsState>((set, get) => ({
  ponds: [],
  activePondId: null,
  isLoading: false,
  error: null,

  loadPonds: async () => {
    if (get().ponds.length > 0) return;
    await fetchPonds(set);
  },
  refreshPonds: async () => {
    await fetchPonds(set);
  },
  selectPond: (pondId) => {
    set({ activePondId: pondId });
  },
  clearError: () => {
    set({ error: null });
  },
}));
