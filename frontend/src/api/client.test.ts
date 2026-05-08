/**
 * apiClient envelope unwrap 測試。
 *
 * 用 axios MockAdapter 風格不引入新依賴：直接 mock `apiClient.get` 拋出 AxiosError，
 * 驗證 response interceptor 正確 unwrap 成 ApiError instance。
 */
import axios, { AxiosError, type AxiosResponse } from "axios";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, apiClient } from "@/api/client";

// 構造 AxiosError helper（response.data 為 envelope 或非 envelope）
function makeAxiosError(status: number, data: unknown): AxiosError {
  const err = new AxiosError("Request failed");
  err.response = {
    status,
    data,
    statusText: "",
    headers: {},
    config: {} as AxiosResponse["config"],
  };
  // axios.isAxiosError 透過 isAxiosError flag 判斷
  (err as { isAxiosError: boolean }).isAxiosError = true;
  return err;
}

describe("apiClient response interceptor", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("unwraps backend envelope error to ApiError with code/message/status", async () => {
    const envelope = {
      error: { code: "POND_NOT_FOUND", message: "找不到池子" },
    };
    vi.spyOn(axios, "isAxiosError").mockReturnValue(true);

    // 模擬 interceptor 接收到的 axios error
    const handler = getResponseRejectionHandler();
    await expect(handler(makeAxiosError(404, envelope))).rejects.toBeInstanceOf(ApiError);

    try {
      await handler(makeAxiosError(404, envelope));
    } catch (e) {
      const err = e as ApiError;
      expect(err.code).toBe("POND_NOT_FOUND");
      expect(err.message).toBe("找不到池子");
      expect(err.status).toBe(404);
    }
  });

  it("falls back to network_error when response has no envelope", async () => {
    vi.spyOn(axios, "isAxiosError").mockReturnValue(true);

    const handler = getResponseRejectionHandler();
    try {
      await handler(makeAxiosError(500, "<html>500 internal</html>"));
    } catch (e) {
      const err = e as ApiError;
      expect(err).toBeInstanceOf(ApiError);
      expect(err.code).toBe("network_error");
      expect(err.status).toBe(500);
    }
  });

  it("ApiError instanceof check works (prototype chain)", () => {
    const err = new ApiError("TEST", "test message", 400);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toBeInstanceOf(Error);
    expect(err.name).toBe("ApiError");
  });
});

/**
 * 從 apiClient.interceptors 中取出註冊的 response error handler。
 * axios 內部把 handler 放在 handlers 陣列。
 */
function getResponseRejectionHandler(): (err: unknown) => Promise<never> {
  const interceptors = (
    apiClient.interceptors.response as unknown as {
      handlers: { rejected?: (err: unknown) => Promise<never> }[];
    }
  ).handlers;
  const rejected = interceptors.find((h) => h.rejected !== undefined)?.rejected;
  if (rejected === undefined) {
    throw new Error("No response rejection handler registered");
  }
  return rejected;
}
