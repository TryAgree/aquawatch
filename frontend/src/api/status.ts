/**
 * Pond status API endpoints. CONTRACT 對齊 backend/app/api/status.py。
 */
import { apiClient } from "@/api/client";
import type { LatestResponse } from "@/types/api";

/**
 * GET /api/v1/ponds/{pond_id}/latest
 * CONTRACT: backend/app/api/status.py:get_pond_latest
 *
 * 結構嚴守架構書 §6.3：{ pond_id, measured_at, metrics{}, status{} }。
 * 無 readings 時 measured_at 與 metrics 全 null（前端 UI 須處理 null 狀態）。
 */
export async function getPondLatest(
  pondId: number,
  signal?: AbortSignal,
): Promise<LatestResponse> {
  const { data } = await apiClient.get<LatestResponse>(`/ponds/${String(pondId)}/latest`, {
    signal,
  });
  return data;
}
