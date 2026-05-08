import { useEffect } from "react";

/**
 * Dashboard polling helper（T3.3 → T3.5 visibility 升級）。
 *
 * 強化 #2 (T3.3)：每次 effect 建立 AbortController；signal 傳給 onRefresh，
 * 切池或 unmount 時 abort。
 *
 * 強化 (T3.5 D5=A)：tab 隱藏立即暫停（clearInterval + abort 進行中 fetch）；
 * tab 重新顯示立即 onRefresh + 重啟 interval。最省資源、切回不錯過資料。
 */
interface UseDashboardPollingOptions {
  /** 當 activePondId 為 null 時不啟動 polling。 */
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
    let intervalId: ReturnType<typeof setInterval> | null = null;

    const tick = (immediate = false) => {
      controller.abort();
      controller = new AbortController();
      void onRefresh(controller.signal);
      void immediate; // marker for code clarity；無需用值
    };

    const start = () => {
      if (intervalId !== null) return;
      intervalId = setInterval(() => {
        tick();
      }, intervalMs);
    };

    const stop = () => {
      if (intervalId !== null) {
        clearInterval(intervalId);
        intervalId = null;
      }
      controller.abort();
    };

    const handleVisibilityChange = () => {
      if (document.visibilityState === "hidden") {
        stop();
      } else {
        // 立即 refresh + 重啟 interval（不錯過 tab 隱藏期間的更新）
        tick(true);
        start();
      }
    };

    // 初始狀態：visible 啟動 / hidden 不啟動
    if (document.visibilityState !== "hidden") {
      start();
    }
    document.addEventListener("visibilitychange", handleVisibilityChange);

    return () => {
      stop();
      document.removeEventListener("visibilitychange", handleVisibilityChange);
    };
    // 不把 onRefresh 放 deps：避免每次 render 重啟 timer
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activePondId, intervalMs]);
}
