import { useState } from "react";

import { ApiError } from "@/api/client";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { useApiError } from "@/hooks/useApiError";
import { cn } from "@/lib/cn";
import { formatRelativeTime } from "@/lib/formatRelativeTime";
import type { AlertRead } from "@/types/api";

/**
 * 該池未處理警報列表（PondDetail 下半段）。
 *
 * 強化（T3.4 D4=B）：resolve 失敗時在該筆 alert 卡內顯示 inline error +
 * 重試按鈕；T3.5 toast 接通後改用 toast 通知。
 *
 * resolving / errorByAlert state 由本元件 local 持有（與其他 alert 列表頁
 * 互不影響）。store 的 resolveAlertById 仍是 single source of truth，這裡
 * 只是包了 per-row UX。
 */
interface OpenAlertsListProps {
  alerts: AlertRead[];
  onResolve: (alertId: number) => Promise<void>;
}

export function OpenAlertsList({ alerts, onResolve }: OpenAlertsListProps) {
  const [resolving, setResolving] = useState<Set<number>>(new Set());
  const [errorByAlert, setErrorByAlert] = useState<Record<number, ApiError>>({});

  const handleResolve = async (id: number) => {
    setResolving((prev) => new Set(prev).add(id));
    setErrorByAlert((prev) => {
      // 避免 dynamic delete（lint 嚴格）；用 destructure rest 移除指定 key
      const { [id]: _removed, ...rest } = prev;
      void _removed;
      return rest;
    });
    try {
      await onResolve(id);
    } catch (err: unknown) {
      const apiErr = err instanceof ApiError ? err : new ApiError("unknown_error", String(err), 0);
      setErrorByAlert((prev) => ({ ...prev, [id]: apiErr }));
    } finally {
      setResolving((prev) => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
    }
  };

  if (alerts.length === 0) {
    return (
      <Card>
        <div className="text-sm text-status-normal num">✓ 目前無未處理警報</div>
      </Card>
    );
  }

  return (
    <div className="space-y-3">
      {alerts.map((a) => (
        <AlertRow
          key={a.id}
          alert={a}
          isResolving={resolving.has(a.id)}
          error={errorByAlert[a.id] ?? null}
          onResolve={() => {
            void handleResolve(a.id);
          }}
        />
      ))}
    </div>
  );
}

interface AlertRowProps {
  alert: AlertRead;
  isResolving: boolean;
  error: ApiError | null;
  onResolve: () => void;
}

function AlertRow({ alert, isResolving, error, onResolve }: AlertRowProps) {
  const { message: errorMessage } = useApiError(error);
  const isCritical = alert.level === "critical";
  const isWarning = alert.level === "warning";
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
      <div className="flex items-start gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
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
            <span className="text-[11px] num text-text-tertiary">
              {formatRelativeTime(alert.triggered_at)}
            </span>
          </div>
          <div className="text-sm text-text-primary">{alert.message}</div>
          {error !== null && (
            <div className="mt-2 text-xs text-status-critical">
              {errorMessage ?? "標記失敗，請重試"}
            </div>
          )}
        </div>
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
      </div>
    </Card>
  );
}
