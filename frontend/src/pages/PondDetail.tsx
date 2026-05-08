import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";

import { toast } from "sonner";

import { resolveAlert } from "@/api/alerts";
import { ApiError } from "@/api/client";
import { listReadings } from "@/api/readings";
import { getPondLatest } from "@/api/status";
import { MetricChart, type MetricChartDataPoint } from "@/components/charts/MetricChart";
import { Header } from "@/components/layout/Header";
import { Card } from "@/components/ui/Card";
import { ErrorCard } from "@/components/ui/ErrorCard";
import { LoadingCard } from "@/components/ui/LoadingCard";
import { MetricDisplay } from "@/components/ui/MetricDisplay";
import { OpenAlertsList } from "@/components/ui/OpenAlertsList";
import { PondInfoSidebar } from "@/components/ui/PondInfoSidebar";
import { RangeTabs, type RangeValue } from "@/components/ui/RangeTabs";
import { apiErrorToMessage, useApiError } from "@/hooks/useApiError";
import { useDashboardPolling } from "@/hooks/useDashboardPolling";
import { useAlertsStore } from "@/stores/alertsStore";
import { usePondsStore } from "@/stores/pondsStore";
import type { AlertRead, LatestResponse, ReadingRead } from "@/types/api";

/**
 * PondDetail page（T3.4，路由 /pond/:id）。
 *
 * 結構（ARCHITECTURE.md §9.2）：
 * - Header（active tab 同步當前池）
 * - 返回 Dashboard 連結
 * - 大數值區（DO/pH/Temp + 趨勢）
 * - Range Tabs (1h/24h/7d，URL ?range= 同步)
 * - 三圖垂直堆疊（DO with critical zone / pH / Temp）
 * - 主區下方：未處理警報列表
 * - 右側：池資訊 sidebar（mobile 全寬）
 *
 * URL 是 source of truth：?range= 與 component state 雙向同步（T3.3 確立 pattern）。
 * Polling 重用 useDashboardPolling（30s tick + AbortController）。
 */

const VALID_RANGES: ReadonlySet<RangeValue> = new Set(["1h", "24h", "7d"]);

export function PondDetail() {
  const { id: idParam } = useParams<{ id: string }>();
  const pondId = Number(idParam);
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const ponds = usePondsStore((s) => s.ponds);
  const loadPonds = usePondsStore((s) => s.loadPonds);

  // 該池 alerts 由 store 管理（與 Dashboard 共享 openAlerts state）
  const openAlerts = useAlertsStore((s) => s.openAlerts);
  const loadOpenAlerts = useAlertsStore((s) => s.loadOpenAlerts);
  const refreshAlerts = useAlertsStore((s) => s.refreshAlerts);

  // T3.5：toast 為 primary feedback；OpenAlertsList 仍保留 inline error fallback
  // （toast 自動消失、inline 不丟失資訊）。失敗時 throw 給 OpenAlertsList 顯 inline。
  const handleResolveAlert = useCallback(
    async (alertId: number) => {
      try {
        await resolveAlert(alertId);
        toast.success("已標記處理");
        await refreshAlerts();
      } catch (err: unknown) {
        const apiErr =
          err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
        toast.error(apiErrorToMessage(apiErr) ?? "標記失敗");
        throw apiErr; // 讓 OpenAlertsList catch 顯示 inline error
      }
    },
    [refreshAlerts],
  );

  const [latest, setLatest] = useState<LatestResponse | null>(null);
  const [readings, setReadings] = useState<ReadingRead[] | null>(null);
  const [readingsError, setReadingsError] = useState<ApiError | null>(null);
  const [latestError, setLatestError] = useState<ApiError | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);

  const { message: latestErrorMessage } = useApiError(latestError);
  const { message: readingsErrorMessage } = useApiError(readingsError);

  // ---------- range from URL（強化 D3=B：URL truth + fallback 24h）----------
  const rangeFromUrl = searchParams.get("range");
  const range: RangeValue =
    rangeFromUrl !== null && VALID_RANGES.has(rangeFromUrl as RangeValue)
      ? (rangeFromUrl as RangeValue)
      : "24h";

  // 若 URL 沒帶 range 或值非法，補進 URL（保持可分享連結 / 一致 pattern）
  useEffect(() => {
    if (rangeFromUrl === null || !VALID_RANGES.has(rangeFromUrl as RangeValue)) {
      setSearchParams({ range: "24h" }, { replace: true });
    }
  }, [rangeFromUrl, setSearchParams]);

  const handleRangeChange = useCallback(
    (next: RangeValue) => {
      setSearchParams({ range: next }, { replace: false });
    },
    [setSearchParams],
  );

  // ---------- mount: ensure ponds + alerts loaded ----------
  useEffect(() => {
    void loadPonds();
    void loadOpenAlerts();
  }, [loadPonds, loadOpenAlerts]);

  // ---------- fetch latest ----------
  useEffect(() => {
    if (Number.isNaN(pondId)) return;
    const controller = new AbortController();
    getPondLatest(pondId, controller.signal)
      .then((d) => {
        setLatest(d);
        setLatestError(null);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const apiErr =
          err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
        setLatestError(apiErr);
      });
    return () => {
      controller.abort();
    };
  }, [pondId, refreshTick]);

  // ---------- fetch readings (range 變化時也 refetch) ----------
  useEffect(() => {
    if (Number.isNaN(pondId)) return;
    const controller = new AbortController();
    listReadings(pondId, { range }, controller.signal)
      .then((d) => {
        setReadings(d);
        setReadingsError(null);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const apiErr =
          err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
        setReadingsError(apiErr);
      });
    return () => {
      controller.abort();
    };
  }, [pondId, range, refreshTick]);

  // ---------- polling: 30s tick → bump refreshTick + refresh alerts ----------
  const onRefresh = useCallback(
    async (signal: AbortSignal) => {
      await refreshAlerts();
      if (!signal.aborted) {
        setRefreshTick((t) => t + 1);
      }
    },
    [refreshAlerts],
  );
  useDashboardPolling({ activePondId: pondId, intervalMs: 30000, onRefresh });

  // ---------- 衍生：該池 alerts + 三圖資料 ----------
  const pondAlerts = useMemo(
    () => openAlerts.filter((a: AlertRead) => a.pond_id === pondId),
    [openAlerts, pondId],
  );

  const doData: MetricChartDataPoint[] = useMemo(
    () => (readings ?? []).map((r) => ({ measured_at: r.measured_at, value: r.do_mg_l })),
    [readings],
  );
  const phData: MetricChartDataPoint[] = useMemo(
    () => (readings ?? []).map((r) => ({ measured_at: r.measured_at, value: r.ph })),
    [readings],
  );
  const tempData: MetricChartDataPoint[] = useMemo(
    () => (readings ?? []).map((r) => ({ measured_at: r.measured_at, value: r.temp_c })),
    [readings],
  );

  const pond = ponds.find((p) => p.id === pondId) ?? null;
  const headerPonds = useMemo(() => ponds.map((p) => ({ id: p.id, name: p.name })), [ponds]);
  const handleHeaderSelect = useCallback(
    (id: number) => {
      void navigate(`/pond/${String(id)}`);
    },
    [navigate],
  );

  // ---------- Render ----------
  if (Number.isNaN(pondId)) {
    return (
      <div className="min-h-screen">
        <Header
          ponds={headerPonds}
          activePondId={null}
          openAlertsCount={openAlerts.length}
          onSelectPond={handleHeaderSelect}
        />
        <main className="max-w-[1440px] mx-auto px-8 lg:px-12 py-8">
          <ErrorCard message="無效的 pond id" />
        </main>
      </div>
    );
  }

  const status = latest?.status.level ?? null;
  const doColor =
    status === "critical"
      ? "var(--status-critical)"
      : status === "warning"
        ? "var(--status-warning)"
        : "var(--text-primary)";
  const isReadingsLoading = readings === null && readingsError === null;
  const readingsErrText = readingsError !== null ? (readingsErrorMessage ?? "讀取資料失敗") : null;

  return (
    <div className="min-h-screen">
      <Header
        ponds={headerPonds}
        activePondId={pondId}
        openAlertsCount={openAlerts.length}
        onSelectPond={handleHeaderSelect}
      />
      <main className="max-w-[1440px] mx-auto px-8 lg:px-12 py-8 space-y-6">
        {/* Back link */}
        <div>
          <Link
            to="/dashboard"
            className="text-xs text-text-tertiary hover:text-text-secondary transition-colors num"
          >
            ← 返回 Dashboard
          </Link>
        </div>

        {/* Pond title */}
        {pond !== null && (
          <h1 className="text-3xl font-semibold tracking-tight">{pond.name}</h1>
        )}

        {/* 大數值區 */}
        {latestError !== null ? (
          <ErrorCard
            message={latestErrorMessage ?? "讀取最新數值失敗"}
            onRetry={() => {
              setRefreshTick((t) => t + 1);
            }}
          />
        ) : latest === null ? (
          <LoadingCard rows={3} />
        ) : (
          <Card>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
              <MetricDisplay
                label="DO"
                value={latest.metrics.do_mg_l}
                unit="mg/L"
                color={doColor}
                trend={latest.status.do_trend}
              />
              <MetricDisplay label="pH" value={latest.metrics.ph} />
              <MetricDisplay label="Temp" value={latest.metrics.temp_c} unit="°C" />
            </div>
          </Card>
        )}

        {/* Range Tabs */}
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">趨勢</h2>
          <RangeTabs value={range} onChange={handleRangeChange} />
        </div>

        {/* 三圖垂直堆疊（D2=A） */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card>
            <h3 className="text-sm font-mono text-text-secondary mb-2">DO (mg/L)</h3>
            <MetricChart
              data={doData}
              metric="do"
              isLoading={isReadingsLoading}
              error={readingsErrText}
            />
          </Card>
          <Card>
            <h3 className="text-sm font-mono text-text-secondary mb-2">pH</h3>
            <MetricChart
              data={phData}
              metric="ph"
              isLoading={isReadingsLoading}
              error={readingsErrText}
            />
          </Card>
          <Card>
            <h3 className="text-sm font-mono text-text-secondary mb-2">Temp (°C)</h3>
            <MetricChart
              data={tempData}
              metric="temp"
              isLoading={isReadingsLoading}
              error={readingsErrText}
            />
          </Card>
        </div>

        {/* 主區（alerts）+ Sidebar（pond info） */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-3">
            <h2 className="text-lg font-semibold">未處理警報</h2>
            <OpenAlertsList alerts={pondAlerts} onResolve={handleResolveAlert} />
          </div>
          <div>
            {pond !== null ? <PondInfoSidebar pond={pond} /> : <LoadingCard rows={3} />}
          </div>
        </div>
      </main>
    </div>
  );
}
