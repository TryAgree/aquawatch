import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { toast } from "sonner";

import { listAlerts, resolveAlert } from "@/api/alerts";
import { ApiError } from "@/api/client";
import { Header } from "@/components/layout/Header";
import { AlertListItem } from "@/components/ui/AlertListItem";
import { Card } from "@/components/ui/Card";
import { ErrorCard } from "@/components/ui/ErrorCard";
import { LoadingCard } from "@/components/ui/LoadingCard";
import { apiErrorToMessage, useApiError } from "@/hooks/useApiError";
import { cn } from "@/lib/cn";
import { EMPTY_NO_FILTER_RESULTS } from "@/lib/emptyStates";
import { usePondsStore } from "@/stores/pondsStore";
import type { AlertRead } from "@/types/api";

/**
 * Alerts 全列表頁（T3.5，路由 /alerts）。
 *
 * 三個 filter 走 URL searchParams（延續 T3.3-T3.4 URL truth pattern）：
 * - status: open | all（後端 alias，預設 open）
 * - pond: 所有池 (all) | id
 * - level: 所有 (all) | info | warning | critical
 *
 * Pagination 寫死前 100 筆（D2=A YAGNI；T2.5 backend hard cap 守護）。
 *
 * Resolve 走 api 直連 → 成功 toast.success / 失敗 toast.error + inline error。
 */

const STATUS_VALUES = ["open", "all"] as const;
type StatusValue = (typeof STATUS_VALUES)[number];
const LEVEL_VALUES = ["all", "info", "warning", "critical"] as const;
type LevelValue = (typeof LEVEL_VALUES)[number];

const FILTER_LIMIT = 100;

export function AlertsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const ponds = usePondsStore((s) => s.ponds);
  const loadPonds = usePondsStore((s) => s.loadPonds);
  const activePondId = usePondsStore((s) => s.activePondId);

  const [alerts, setAlerts] = useState<AlertRead[] | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);
  const [resolving, setResolving] = useState<Set<number>>(new Set());
  const [errorByAlert, setErrorByAlert] = useState<Record<number, ApiError>>({});
  const { message: errorMessage } = useApiError(error);

  // ---------- read filters from URL ----------
  const statusFilter: StatusValue = STATUS_VALUES.includes(searchParams.get("status") as StatusValue)
    ? (searchParams.get("status") as StatusValue)
    : "open";
  const levelFilter: LevelValue = LEVEL_VALUES.includes(searchParams.get("level") as LevelValue)
    ? (searchParams.get("level") as LevelValue)
    : "all";
  const pondFilterRaw = searchParams.get("pond");
  const pondFilterId =
    pondFilterRaw !== null && pondFilterRaw !== "all" ? Number(pondFilterRaw) : null;

  const updateFilter = useCallback(
    (key: "status" | "level" | "pond", value: string) => {
      const next = new URLSearchParams(searchParams);
      if (value === "default") {
        next.delete(key);
      } else {
        next.set(key, value);
      }
      setSearchParams(next, { replace: false });
    },
    [searchParams, setSearchParams],
  );

  // ---------- mount: load ponds ----------
  useEffect(() => {
    void loadPonds();
  }, [loadPonds]);

  // ---------- fetch alerts whenever filter changes ----------
  useEffect(() => {
    const controller = new AbortController();
    listAlerts({
      status: statusFilter,
      level: levelFilter === "all" ? undefined : levelFilter,
      pond_id: pondFilterId ?? undefined,
    })
      .then((data) => {
        if (controller.signal.aborted) return;
        setAlerts(data.slice(0, FILTER_LIMIT));
        setError(null);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const apiErr =
          err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
        setError(apiErr);
      });
    return () => {
      controller.abort();
    };
  }, [statusFilter, levelFilter, pondFilterId, refreshTick]);

  // ---------- resolve handler with toast feedback ----------
  const handleResolve = useCallback(async (id: number) => {
    setResolving((prev) => new Set(prev).add(id));
    setErrorByAlert((prev) => {
      const { [id]: _removed, ...rest } = prev;
      void _removed;
      return rest;
    });
    try {
      await resolveAlert(id);
      toast.success("已標記處理");
      setRefreshTick((t) => t + 1);
    } catch (err: unknown) {
      const apiErr = err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
      setErrorByAlert((prev) => ({ ...prev, [id]: apiErr }));
      toast.error(apiErrorToMessage(apiErr) ?? "標記失敗");
    } finally {
      setResolving((prev) => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
    }
  }, []);

  // ---------- Header glue（不影響 alerts 頁，但選池導航回 dashboard） ----------
  const headerPonds = useMemo(() => ponds.map((p) => ({ id: p.id, name: p.name })), [ponds]);
  const handleHeaderSelect = useCallback(
    (id: number) => {
      void navigate(`/dashboard?pond=${String(id)}`);
    },
    [navigate],
  );

  // ---------- Render ----------
  const truncated = alerts !== null && alerts.length === FILTER_LIMIT;

  return (
    <div className="min-h-screen">
      <Header
        ponds={headerPonds}
        activePondId={activePondId}
        openAlertsCount={(alerts ?? []).filter((a) => a.resolved_at === null).length}
        onSelectPond={handleHeaderSelect}
        alertsActive
      />
      <main className="max-w-[1440px] mx-auto px-4 sm:px-8 lg:px-12 py-8 space-y-6">
        <h1 className="text-3xl font-semibold tracking-tight">警報</h1>

        {/* Filter bar */}
        <Card>
          <div className="flex flex-wrap items-center gap-x-6 gap-y-3 text-sm">
            <FilterGroup
              label="狀態"
              options={[
                { value: "open", label: "未處理" },
                { value: "all", label: "全部" },
              ]}
              activeValue={statusFilter}
              onChange={(v) => {
                updateFilter("status", v);
              }}
            />
            <FilterGroup
              label="池"
              options={[
                { value: "all", label: "所有池" },
                ...ponds.map((p) => ({ value: String(p.id), label: p.name })),
              ]}
              activeValue={pondFilterRaw ?? "all"}
              onChange={(v) => {
                updateFilter("pond", v);
              }}
            />
            <FilterGroup
              label="等級"
              options={[
                { value: "all", label: "全部" },
                { value: "critical", label: "critical" },
                { value: "warning", label: "warning" },
                { value: "info", label: "info" },
              ]}
              activeValue={levelFilter}
              onChange={(v) => {
                updateFilter("level", v);
              }}
            />
          </div>
        </Card>

        {/* Results */}
        {error !== null ? (
          <ErrorCard
            message={errorMessage ?? "載入警報失敗"}
            onRetry={() => {
              setRefreshTick((t) => t + 1);
            }}
          />
        ) : alerts === null ? (
          <LoadingCard rows={4} />
        ) : alerts.length === 0 ? (
          <Card>
            <div className="text-sm text-text-secondary num">{EMPTY_NO_FILTER_RESULTS}</div>
          </Card>
        ) : (
          <div className="space-y-3">
            {alerts.map((a) => {
              const pondName = ponds.find((p) => p.id === a.pond_id)?.name;
              return (
                <AlertListItem
                  key={a.id}
                  alert={a}
                  pondName={pondName}
                  isResolving={resolving.has(a.id)}
                  error={errorByAlert[a.id] ?? null}
                  onResolve={
                    a.resolved_at === null
                      ? () => {
                          void handleResolve(a.id);
                        }
                      : undefined
                  }
                />
              );
            })}
            {truncated && (
              <div className="text-center text-xs text-text-tertiary num pt-2">
                顯示前 {String(FILTER_LIMIT)} 筆
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

interface FilterOption {
  value: string;
  label: string;
}

interface FilterGroupProps {
  label: string;
  options: FilterOption[];
  activeValue: string;
  onChange: (value: string) => void;
}

function FilterGroup({ label, options, activeValue, onChange }: FilterGroupProps) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-xs uppercase tracking-wider text-text-tertiary shrink-0">
        {label}
      </span>
      <div className="flex flex-wrap items-center gap-1">
        {options.map((opt) => {
          const isActive = opt.value === activeValue;
          return (
            <button
              key={opt.value}
              type="button"
              aria-pressed={isActive}
              onClick={() => {
                onChange(opt.value);
              }}
              className={cn(
                "px-2 py-1 text-xs rounded-md transition-colors",
                isActive
                  ? "bg-bg-overlay text-text-primary"
                  : "text-text-secondary hover:text-text-primary hover:bg-bg-overlay/50",
              )}
            >
              {opt.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
