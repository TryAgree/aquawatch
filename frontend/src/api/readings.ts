/**
 * Readings API endpoints. CONTRACT 對齊 backend/app/api/readings.py。
 *
 * 後端改路徑時 grep `CONTRACT:` 立刻找到對應前端位置（contract drift 早期防線）。
 */
import { apiClient } from "@/api/client";
import type {
  ListReadingsParams,
  ReadingBatchCreate,
  ReadingCreate,
  ReadingRead,
} from "@/types/api";

/**
 * GET /api/v1/ponds/{pond_id}/readings
 * CONTRACT: backend/app/api/readings.py:list_readings
 *
 * `signal` 支援 AbortController（T3.3 polling 切池時取消舊 request 用）。
 */
export async function listReadings(
  pondId: number,
  params?: ListReadingsParams,
  signal?: AbortSignal,
): Promise<ReadingRead[]> {
  const { data } = await apiClient.get<ReadingRead[]>(`/ponds/${String(pondId)}/readings`, {
    params,
    signal,
  });
  return data;
}

/**
 * POST /api/v1/ponds/{pond_id}/readings
 * CONTRACT: backend/app/api/readings.py:create_reading
 *
 * measured_at 必須含時區（後端 schema 嚴格拒 naive datetime）。
 */
export async function createReading(pondId: number, payload: ReadingCreate): Promise<ReadingRead> {
  const { data } = await apiClient.post<ReadingRead>(
    `/ponds/${String(pondId)}/readings`,
    payload,
  );
  return data;
}

/**
 * POST /api/v1/ponds/{pond_id}/readings/batch
 * CONTRACT: backend/app/api/readings.py:create_readings_batch
 *
 * batch atomic：任一筆失敗整批 rollback（後端 flush + rollback 保證）。
 */
export async function createReadingBatch(
  pondId: number,
  payload: ReadingBatchCreate,
): Promise<ReadingRead[]> {
  const { data } = await apiClient.post<ReadingRead[]>(
    `/ponds/${String(pondId)}/readings/batch`,
    payload,
  );
  return data;
}
