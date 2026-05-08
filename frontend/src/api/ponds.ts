/**
 * Ponds API endpoints. CONTRACT 對齊 backend/app/api/ponds.py。
 *
 * 後端改路徑時 grep `CONTRACT:` 立刻找到對應前端位置（contract drift 早期防線）。
 */
import { apiClient } from "@/api/client";
import type { PondCreate, PondRead, PondUpdate } from "@/types/api";

/**
 * GET /api/v1/ponds
 * CONTRACT: backend/app/api/ponds.py:list_ponds
 */
export async function listPonds(): Promise<PondRead[]> {
  const { data } = await apiClient.get<PondRead[]>("/ponds");
  return data;
}

/**
 * GET /api/v1/ponds/{pond_id}
 * CONTRACT: backend/app/api/ponds.py:get_pond
 */
export async function getPond(pondId: number): Promise<PondRead> {
  const { data } = await apiClient.get<PondRead>(`/ponds/${String(pondId)}`);
  return data;
}

/**
 * POST /api/v1/ponds
 * CONTRACT: backend/app/api/ponds.py:create_pond
 */
export async function createPond(payload: PondCreate): Promise<PondRead> {
  const { data } = await apiClient.post<PondRead>("/ponds", payload);
  return data;
}

/**
 * PATCH /api/v1/ponds/{pond_id}
 * CONTRACT: backend/app/api/ponds.py:update_pond
 *
 * 注意：stocked_at 不可改（後端 PondUpdate schema extra='forbid' 守）。
 */
export async function updatePond(pondId: number, payload: PondUpdate): Promise<PondRead> {
  const { data } = await apiClient.patch<PondRead>(`/ponds/${String(pondId)}`, payload);
  return data;
}
