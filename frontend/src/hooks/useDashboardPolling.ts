import { useEffect } from "react";

/**
 * Dashboard polling helper（T3.3）。
 *
 * 強化（阿恩本輪 #2）：每次 effect 建立 AbortController；signal 傳給 onRefresh，
 * 切池或 unmount 時 abort。避免「使用者快速切 tab，舊 pond 的 polling response
 * 蓋掉新 pond 畫面」。
 *
 * Tab visible / hidden 不處理（YAGNI；T3.5 RWD 階段再加 visibilitychange 暫停）。
 *
 * 用法：
 * ```tsx
 * useDashboardPolling({
 *   activePondId,
 *   intervalMs: 30000,
 *   onRefresh: (signal) => {
 *     await Promise.all([refreshAlerts(signal), getPondLatest(activePondId, signal), ...]);
 *   },
 * });
 * ```
 */
interface UseDashboardPollingOptions {
  /** 當 activePondId 為 null 時不啟動 polling（無 pond 可 refresh）。 */
  activePondId: number | null;
  /** 預設 30000ms（30s）。 */
  intervalMs?: number;
  /** 每次 tick 呼叫；signal 用於取消子 fetch。 */
  onRefresh: (signal: AbortSignal) => Promise<void> | void;
}

export function useDashboardPolling({
  activePondId,
  intervalMs = 30000,
  onRefresh,
}: UseDashboardPollingOptions): void {
  useEffect(() => {
    if (activePondId === null) return;

    let controller = new AbortController();
    const tick = () => {
      // 上一輪未完成就 abort，避免 race
      controller.abort();
      controller = new AbortController();
      void onRefresh(controller.signal);
    };

    const intervalId = setInterval(tick, intervalMs);
    return () => {
      clearInterval(intervalId);
      controller.abort();
    };
    // 阿恩明確排除：activePondId 變化重啟 timer（onRefresh 由呼叫端用 useCallback 鎖）
    // 不把 onRefresh 放 deps：避免每次 render 重啟 timer
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activePondId, intervalMs]);
}
