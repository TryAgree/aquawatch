import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { ApiError } from "@/api/client";
import { listReadings } from "@/api/readings";
import { getPondLatest } from "@/api/status";
import { MetricChart } from "@/components/charts/MetricChart";
import { Header } from "@/components/layout/Header";
import { Card } from "@/components/ui/Card";
import { ErrorCard } from "@/components/ui/ErrorCard";
import { LoadingCard } from "@/components/ui/LoadingCard";
import { PondCard } from "@/components/ui/PondCard";
import { useApiError } from "@/hooks/useApiError";
import { useDashboardPolling } from "@/hooks/useDashboardPolling";
import { useAlertsStore } from "@/stores/alertsStore";
import { usePondsStore } from "@/stores/pondsStore";
import type { AlertRead, LatestResponse, ReadingRead } from "@/types/api";

/**
 * Dashboard 真實版（T3.3）。
 *
 * URL 是 source of truth（強化 #1）：
 * - useSearchParams 讀 ?pond=N → 同步進 store 的 activePondId（單向）
 * - tab 點擊 → setSearchParams → useEffect 觸發 store 同步
 * - 不會雙向更新無限迴圈
 *
 * Polling（強化 #2）：useDashboardPolling 內以 AbortController 守備
 * race condition；切池或 unmount 時 abort。
 */

const SPARKLINE_POINTS = 8;

export function Dashboard() {
  const [searchParams, setSearchParams] = useSearchParams();
  const ponds = usePondsStore((s) => s.ponds);
  const pondsLoading = usePondsStore((s) => s.isLoading);
  const pondsError = usePondsStore((s) => s.error);
  const loadPonds = usePondsStore((s) => s.loadPonds);
  const refreshPonds = usePondsStore((s) => s.refreshPonds);
  const activePondId = usePondsStore((s) => s.activePondId);
  const selectPond = usePondsStore((s) => s.selectPond);

  const openAlerts = useAlertsStore((s) => s.openAlerts);
  const loadOpenAlerts = useAlertsStore((s) => s.loadOpenAlerts);
  const refreshAlerts = useAlertsStore((s) => s.refreshAlerts);

  const [latestByPond, setLatestByPond] = useState<Record<number, LatestResponse | null>>({});
  const [sparkByPond, setSparkByPond] = useState<Record<number, number[] | null>>({});
  const [activeReadings, setActiveReadings] = useState<ReadingRead[] | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);
  const [perPondError, setPerPondError] = useState<ApiError | null>(null);
  const [chartError, setChartError] = useState<ApiError | null>(null);
  const { message: pondsErrorMessage } = useApiError(pondsError);
  const { message: perPondErrorMessage } = useApiError(perPondError);

  // ---------- 初次 mount：load ponds + alerts ----------
  useEffect(() => {
    void loadPonds();
    void loadOpenAlerts();
  }, [loadPonds, loadOpenAlerts]);

  // ---------- URL → store 單向同步 ----------
  useEffect(() => {
    if (ponds.length === 0) return;
    const urlPondId = Number(searchParams.get("pond"));
    const validUrlId = ponds.find((p) => p.id === urlPondId)?.id;
    const fallbackId = ponds[0]?.id ?? null;
    const desiredId = validUrlId ?? fallbackId;
    if (desiredId !== activePondId) {
      selectPond(desiredId);
    }
    // 若 URL 沒有 pond 參數但有 fallback，補進 URL（保持可分享連結）
    if (validUrlId === undefined && fallbackId !== null) {
      setSearchParams({ pond: String(fallbackId) }, { replace: true });
    }
  }, [ponds, searchParams, activePondId, selectPond, setSearchParams]);

  // ---------- tab 點擊：寫 URL（store 由 useEffect 同步） ----------
  const handleSelectPond = useCallback(
    (pondId: number) => {
      setSearchParams({ pond: String(pondId) }, { replace: false });
    },
    [setSearchParams],
  );

  // ---------- 三池 latest + sparkline 統一抓（D1=A）----------
  useEffect(() => {
    if (ponds.length === 0) return;
    const controller = new AbortController();

    const fetchAll = async () => {
      try {
        const [latests, allReadings] = await Promise.all([
          Promise.all(ponds.map((p) => getPondLatest(p.id, controller.signal))),
          Promise.all(
            ponds.map((p) =>
              listReadings(p.id, { range: "24h", limit: SPARKLINE_POINTS }, controller.signal),
            ),
          ),
        ]);
        if (controller.signal.aborted) return;
        const latestMap: Record<number, LatestResponse | null> = {};
        const sparkMap: Record<number, number[] | null> = {};
        ponds.forEach((p, i) => {
          latestMap[p.id] = latests[i] ?? null;
          const readings = allReadings[i] ?? [];
          sparkMap[p.id] = readings.length >= 2 ? readings.map((r) => r.do_mg_l) : null;
        });
        setLatestByPond(latestMap);
        setSparkByPond(sparkMap);
        setPerPondError(null);
      } catch (err: unknown) {
        if (controller.signal.aborted) return;
        const apiErr =
          err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
        setPerPondError(apiErr);
      }
    };

    void fetchAll();
    return () => {
      controller.abort();
    };
  }, [ponds, refreshTick]);

  // ---------- active pond 24h 完整 readings（給 MetricChart）----------
  useEffect(() => {
    if (activePondId === null) return;
    const controller = new AbortController();
    listReadings(activePondId, { range: "24h" }, controller.signal)
      .then((readings) => {
        setActiveReadings(readings);
        setChartError(null);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const apiErr =
          err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
        setChartError(apiErr);
      });
    return () => {
      controller.abort();
    };
  }, [activePondId, refreshTick]);

  const chartData = useMemo(
    () => (activeReadings ?? []).map((r) => ({ measured_at: r.measured_at, value: r.do_mg_l })),
    [activeReadings],
  );
  const { message: chartErrorMessage } = useApiError(chartError);

  // ---------- Polling（強化 #2 AbortController） ----------
  const onRefresh = useCallback(
    async (signal: AbortSignal) => {
      // 強制重抓 alerts
      await refreshAlerts();
      // 觸發 latest + readings 重抓（透過 refreshTick）
      if (!signal.aborted) {
        setRefreshTick((t) => t + 1);
      }
    },
    [refreshAlerts],
  );

  useDashboardPolling({
    activePondId,
    intervalMs: 30000,
    onRefresh,
  });

  // ---------- 衍生：每池的 alerts 過濾 ----------
  const alertsByPond = useMemo(() => {
    const map: Record<number, AlertRead[]> = {};
    for (const a of openAlerts) {
      (map[a.pond_id] ??= []).push(a);
    }
    return map;
  }, [openAlerts]);

  const headerPonds = useMemo(() => ponds.map((p) => ({ id: p.id, name: p.name })), [ponds]);

  // ---------- Render ----------
  return (
    <div className="min-h-screen">
      <Header
        ponds={headerPonds}
        activePondId={activePondId}
        openAlertsCount={openAlerts.length}
        onSelectPond={handleSelectPond}
      />
      <main className="max-w-[1440px] mx-auto px-8 lg:px-12 py-8 space-y-6">
        {pondsError !== null && (
          <ErrorCard
            message={pondsErrorMessage ?? "載入養殖池清單失敗"}
            onRetry={() => {
              void refreshPonds();
            }}
          />
        )}
        {perPondError !== null && (
          <ErrorCard
            message={perPondErrorMessage ?? "讀取池資料失敗"}
            onRetry={() => {
              setRefreshTick((t) => t + 1);
            }}
          />
        )}

        {pondsLoading && ponds.length === 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <LoadingCard variant="pondCard" />
            <LoadingCard variant="pondCard" />
            <LoadingCard variant="pondCard" />
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {ponds.map((p) => (
              <PondCard
                key={p.id}
                pond={p}
                latest={latestByPond[p.id] ?? null}
                openAlerts={alertsByPond[p.id] ?? []}
                sparklineData={sparkByPond[p.id] ?? null}
              />
            ))}
          </div>
        )}

        <Card>
          <h3 className="text-sm font-mono text-text-secondary mb-4">
            DO 24h trend
            {activePondId !== null && ` — ${ponds.find((p) => p.id === activePondId)?.name ?? ""}`}
          </h3>
          <MetricChart
            data={chartData}
            metric="do"
            isLoading={activePondId !== null && activeReadings === null && chartError === null}
            error={chartError !== null ? (chartErrorMessage ?? "讀取資料失敗") : null}
          />
        </Card>

        <div className="text-right text-xs text-text-tertiary num pt-4">
          <Link to="/showcase" className="hover:text-text-secondary">
            Design System ↗
          </Link>
        </div>
      </main>
    </div>
  );
}
