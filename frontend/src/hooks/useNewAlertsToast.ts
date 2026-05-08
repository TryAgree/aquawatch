import { useEffect, useRef } from "react";
import { toast } from "sonner";

import { useAlertsStore } from "@/stores/alertsStore";
import { usePondsStore } from "@/stores/pondsStore";
import type { AlertRead } from "@/types/api";

/**
 * 偵測新警報並自動觸發 toast（T3.5 強化 #1）。
 *
 * 設計：
 * - 初次載入靜默：第一次 openAlerts 變化只記錄 ID set，不跳 toast
 * - 後續 polling 引入新 critical/warning alert → 各跳一次 toast
 * - critical 顯示 8s（嚴重）/ warning 顯示 5s / info 不跳
 *
 * 掛載點：在 root layout 元件（main.tsx 內）mount 一次即可（store 是全域）。
 */
export function useNewAlertsToast(): void {
  const openAlerts = useAlertsStore((s) => s.openAlerts);
  const ponds = usePondsStore((s) => s.ponds);

  const isInitialLoadRef = useRef(true);
  const prevAlertIdsRef = useRef<Set<number>>(new Set());

  useEffect(() => {
    const currentIds = new Set(openAlerts.map((a) => a.id));

    if (isInitialLoadRef.current) {
      // 第一次：只記錄 baseline，不跳 toast（避免進場炸滿 toast）
      prevAlertIdsRef.current = currentIds;
      isInitialLoadRef.current = false;
      return;
    }

    const newAlerts = openAlerts.filter((a) => !prevAlertIdsRef.current.has(a.id));
    newAlerts.forEach((alert: AlertRead) => {
      const pondName = ponds.find((p) => p.id === alert.pond_id)?.name ?? `池 #${String(alert.pond_id)}`;
      const title = `${pondName}: ${alert.category}`;

      if (alert.level === "critical") {
        toast.error(title, { description: alert.message, duration: 8000 });
      } else if (alert.level === "warning") {
        toast.warning(title, { description: alert.message, duration: 5000 });
      }
      // info 不跳 toast（噪音控制）
    });

    prevAlertIdsRef.current = currentIds;
  }, [openAlerts, ponds]);
}
