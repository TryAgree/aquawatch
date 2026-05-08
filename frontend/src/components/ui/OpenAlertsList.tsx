import { useState } from "react";

import { ApiError } from "@/api/client";
import { AlertListItem } from "@/components/ui/AlertListItem";
import { Card } from "@/components/ui/Card";
import { EMPTY_NO_OPEN_ALERTS } from "@/lib/emptyStates";
import type { AlertRead } from "@/types/api";

/**
 * 該池未處理警報列表（PondDetail 下半段）。
 *
 * T3.5 重構：抽 AlertListItem 共用元件；OpenAlertsList 持有 per-row resolving
 * + error map state，讓 inline error 與 toast 可並存（toast 由呼叫端自處理）。
 */
interface OpenAlertsListProps {
  alerts: AlertRead[];
  /** 預期：成功 resolve = 不 throw；失敗 = throw（讓 inline error 顯示） */
  onResolve: (alertId: number) => Promise<void>;
}

export function OpenAlertsList({ alerts, onResolve }: OpenAlertsListProps) {
  const [resolving, setResolving] = useState<Set<number>>(new Set());
  const [errorByAlert, setErrorByAlert] = useState<Record<number, ApiError>>({});

  const handleResolve = async (id: number) => {
    setResolving((prev) => new Set(prev).add(id));
    setErrorByAlert((prev) => {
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
        <div className="text-sm text-status-normal num">{EMPTY_NO_OPEN_ALERTS}</div>
      </Card>
    );
  }

  return (
    <div className="space-y-3">
      {alerts.map((a) => (
        <AlertListItem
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
