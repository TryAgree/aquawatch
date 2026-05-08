/**
 * MetricChart — 將 ChartPreviewSvg 包成可接 pond 真實 readings 的元件。
 *
 * 設計（D4=B）：ChartPreviewSvg 保持純展示（showcase 仍用 hardcoded fallback），
 * MetricChart 處理 fetch + loading + error。T3.4 換 Recharts 時只動 ChartPreviewSvg
 * 內部，MetricChart 介面不變。
 *
 * 不自己 set polling interval：呼叫端（Dashboard）控制 refresh 時機（傳新 pondId
 * 觸發 refetch；polling 由 useDashboardPolling 統一驅動）。
 */
import { useEffect, useState } from "react";

import { listReadings } from "@/api/readings";
import { ApiError } from "@/api/client";
import { ChartPreviewSvg } from "@/components/charts/ChartPreviewSvg";
import { ErrorCard } from "@/components/ui/ErrorCard";
import { LoadingCard } from "@/components/ui/LoadingCard";
import { useApiError } from "@/hooks/useApiError";
import { formatRelativeTime } from "@/lib/formatRelativeTime";
import type { ReadingRead } from "@/types/api";

interface MetricChartProps {
  pondId: number | null;
  /** 預設 24h（與 Dashboard 主視圖一致） */
  range?: "1h" | "24h" | "7d";
  /** 觸發 refetch；polling 時 Dashboard 把當前 tick 數字傳進來 */
  refreshKey?: number;
}

export function MetricChart({ pondId, range = "24h", refreshKey = 0 }: MetricChartProps) {
  const [readings, setReadings] = useState<ReadingRead[] | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [retryToken, setRetryToken] = useState(0);
  const { message: errorMessage } = useApiError(error);

  useEffect(() => {
    if (pondId === null) return;
    const controller = new AbortController();
    listReadings(pondId, { range }, controller.signal)
      .then((data) => {
        setReadings(data);
        setError(null);
      })
      .catch((err: unknown) => {
        // axios 在 abort 時拋 CanceledError；不顯示錯誤
        if (controller.signal.aborted) return;
        const apiErr = err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
        setError(apiErr);
      });
    return () => {
      controller.abort();
    };
  }, [pondId, range, refreshKey, retryToken]);

  if (pondId === null) return <LoadingCard rows={4} />;
  if (error !== null) {
    return (
      <ErrorCard
        message={errorMessage ?? "讀取資料失敗"}
        onRetry={() => {
          setRetryToken((t) => t + 1);
        }}
      />
    );
  }
  if (readings === null) return <LoadingCard rows={4} />;
  if (readings.length < 2) {
    // 資料太少：顯示 placeholder 文字（不畫線避免假象）
    return <ErrorCard message="尚無足夠讀數可繪製趨勢（需至少 2 筆）" />;
  }

  const series = readings.map((r) => r.do_mg_l);
  const lastReading = readings[readings.length - 1];
  // readings.length >= 2 已保證 lastReading 存在；TS noUncheckedIndexedAccess 顯式 narrow
  if (lastReading === undefined) return null;
  const lastValueText = `DO ${lastReading.do_mg_l.toFixed(2)}`;
  const lastTimeText = formatRelativeTime(lastReading.measured_at);

  return (
    <ChartPreviewSvg
      width="100%"
      showLegend={false}
      showCriticalZone
      data={series}
      lastValueText={lastValueText}
      lastTimeText={lastTimeText}
    />
  );
}
