/**
 * AquaWatch axios client。所有 HTTP 請求一律走此 instance（MODULE.md §6）。
 *
 * 設計（D1=B / D2=A）：
 * - baseURL 從 `import.meta.env.VITE_API_BASE_URL` 讀，fallback 防 .env 丟失
 * - response interceptor 集中 unwrap envelope，throw type-safe ApiError
 * - dev mode 印 [API] METHOD url（`import.meta.env.DEV` gate；prod build 自動移除）
 *
 * Backend envelope 由 main.py::_envelope 產生，shape：
 *   { error: { code, message, details? } }
 */
import axios, { AxiosError, type AxiosInstance } from "axios";

import { isApiErrorEnvelope } from "@/types/api";

/**
 * 後端 envelope error 的 type-safe wrapper。
 *
 * Object.setPrototypeOf 是 ES5 target 守備：extends Error 在 ES5 編譯時會破壞
 * prototype chain，導致 `instanceof ApiError` 失靈。Vite 預設 ES2020+ 不會踩，
 * 但業界標準寫法保留——將來換 build target 不必再翻舊帳。
 */
export class ApiError extends Error {
  // 顯式宣告（TS6 erasableSyntaxOnly 禁用 constructor parameter properties）
  public code: string;
  public status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    Object.setPrototypeOf(this, ApiError.prototype);
  }
}

const BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://localhost:8000/api/v1";

export const apiClient: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 5000,
  headers: { "Content-Type": "application/json" },
});

// ---------------------------------------------------------------------------
// Request interceptor — dev mode 觀察 API call
// ---------------------------------------------------------------------------
apiClient.interceptors.request.use((config) => {
  if (import.meta.env.DEV) {
    console.log(`[API] ${(config.method ?? "GET").toUpperCase()} ${config.url ?? ""}`);
  }
  return config;
});

// ---------------------------------------------------------------------------
// Response interceptor — unwrap envelope → throw ApiError
// ---------------------------------------------------------------------------
apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error)) {
      const axiosErr: AxiosError = error;
      const responseData = axiosErr.response?.data;
      const httpStatus = axiosErr.response?.status ?? 0;

      if (isApiErrorEnvelope(responseData)) {
        return Promise.reject(
          new ApiError(responseData.error.code, responseData.error.message, httpStatus),
        );
      }
      // 非 envelope 形態（例如 timeout / network error / unexpected 5xx）
      return Promise.reject(new ApiError("network_error", axiosErr.message, httpStatus));
    }

    // 非 axios error（不應該發生，但保險）
    if (error instanceof Error) {
      return Promise.reject(new ApiError("unknown_error", error.message, 0));
    }
    return Promise.reject(new ApiError("unknown_error", String(error), 0));
  },
);
