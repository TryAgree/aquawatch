import { ApiError } from "@/api/client";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { useApiError } from "@/hooks/useApiError";
import { cn } from "@/lib/cn";
import { formatRelativeTime } from "@/lib/formatRelativeTime";
import type { AlertRead } from "@/types/api";

/**
 * 單筆 alert row（T3.5 從 OpenAlertsList 抽出）。
 *
 * 用於 PondDetail（per-pond alerts，無 pondName）+ AlertsPage（all alerts，
 * 顯示 pondName）。已 resolved 的 alert 不顯示「標記已處理」按鈕。
 */
interface AlertListItemProps {
  alert: AlertRead;
  /** AlertsPage 全列表會傳入；PondDetail per-pond 不傳 */
  pondName?: string;
  isResolving: boolean;
  error: ApiError | null;
  /** 已 resolved 的 alert 不顯示按鈕；undefined 等同隱藏 */
  onResolve?: () => void;
}

export function AlertListItem({
  alert,
  pondName,
  isResolving,
  error,
  onResolve,
}: AlertListItemProps) {
  const { message: errorMessage } = useApiError(error);
  const isCritical = alert.level === "critical";
  const isWarning = alert.level === "warning";
  const isResolved = alert.resolved_at !== null;
  const showResolveButton = onResolve !== undefined && !isResolved;

  return (
    <Card className="relative">
      {(isCritical || isWarning) && (
        <div
          className={cn(
            "absolute left-0 top-0 bottom-0 w-[2px] rounded-l-lg",
            isCritical && "bg-status-critical",
            isWarning && "bg-status-warning",
          )}
        />
      )}
      <div className="flex flex-col sm:flex-row sm:items-start gap-3 sm:gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2 mb-1">
            <span
              className={cn(
                "text-[11px] num uppercase tracking-wider",
                isCritical && "text-status-critical",
                isWarning && "text-status-warning",
                !isCritical && !isWarning && "text-text-secondary",
              )}
            >
              {alert.level} · {alert.category}
            </span>
            {pondName !== undefined && (
              <span className="text-[11px] text-text-secondary">{pondName}</span>
            )}
            <span className="text-[11px] num text-text-tertiary">
              {formatRelativeTime(alert.triggered_at)}
            </span>
            {isResolved && (
              <span className="text-[11px] num text-status-normal">已處理</span>
            )}
          </div>
          <div className="text-sm text-text-primary">{alert.message}</div>
          {error !== null && (
            <div className="mt-2 text-xs text-status-critical">
              {errorMessage ?? "標記失敗，請重試"}
            </div>
          )}
        </div>
        {showResolveButton && (
          <div className="shrink-0">
            <Button
              variant="ghost"
              disabled={isResolving}
              onClick={() => {
                onResolve();
              }}
            >
              {isResolving ? "處理中…" : error !== null ? "重試" : "標記已處理"}
            </Button>
          </div>
        )}
      </div>
    </Card>
  );
}
