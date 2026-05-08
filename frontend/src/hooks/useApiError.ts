/**
 * 將 ApiError 轉成 user-friendly 訊息（中文）。
 *
 * T3.2 不接 toast UI（T3.3 裝 sonner 才接）；本 hook 純粹是字串轉換工具，
 * 元件層拿 message 自行 render（inline error / banner / 之後接 toast）。
 *
 * Mapping table 對齊 backend HTTPException 拋出的 code 字面值（讀
 * `backend/app/api/*.py` 的 `detail={"code": ...}` 字串值）。
 */
import { ApiError } from "@/api/client";

const ERROR_CODE_MESSAGES: Record<string, string> = {
  // Backend HTTPException codes（搜尋 detail={"code":...}）
  POND_NOT_FOUND: "找不到指定的養殖池",
  ALERT_NOT_FOUND: "找不到指定的警報",
  READING_INTEGRITY_ERROR: "讀數寫入衝突，請重試",
  VALIDATION_ERROR: "輸入資料格式錯誤",

  // Client-side codes（client.ts 產生）
  network_error: "網路連線異常，請檢查後端服務或網路狀態",
  unknown_error: "發生未預期錯誤",

  // 通用 HTTP_<status>
  HTTP_401: "尚未登入",
  HTTP_403: "沒有權限存取此資源",
  HTTP_404: "找不到資源",
  HTTP_500: "伺服器錯誤，請稍後再試",
  HTTP_503: "伺服器暫時無法使用",
};

interface UseApiErrorResult {
  /** user-friendly 訊息；error 為 null 時回 null */
  message: string | null;
}

export function useApiError(error: ApiError | null): UseApiErrorResult {
  return { message: apiErrorToMessage(error) };
}

/**
 * Pure function 版（T3.5）：可在 callback / store / 非元件層使用，
 * 與 useApiError hook 共用同一 mapping table。
 */
export function apiErrorToMessage(error: ApiError | null): string | null {
  if (error === null) return null;
  return ERROR_CODE_MESSAGES[error.code] ?? error.message;
}
