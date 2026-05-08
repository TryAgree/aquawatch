/**
 * Alerts API endpoints. CONTRACT 對齊 backend/app/api/alerts.py。
 */
import { apiClient } from "@/api/client";
import type { AlertRead, ListAlertsParams } from "@/types/api";

/**
 * GET /api/v1/alerts
 * CONTRACT: backend/app/api/alerts.py:list_alerts
 *
 * 預設 status=open（只回未 resolved）。前端 dashboard 預設拉 open。
 */
export async function listAlerts(params?: ListAlertsParams): Promise<AlertRead[]> {
  const { data } = await apiClient.get<AlertRead[]>("/alerts", { params });
  return data;
}

/**
 * POST /api/v1/alerts/{alert_id}/resolve
 * CONTRACT: backend/app/api/alerts.py:resolve_alert
 *
 * idempotent：已 resolved 的 alert 直接回 200，不重設 resolved_at。
 * IDOR 守備：他人 alerts 回 404。
 */
export async function resolveAlert(alertId: number): Promise<AlertRead> {
  const { data } = await apiClient.post<AlertRead>(`/alerts/${String(alertId)}/resolve`);
  return data;
}
