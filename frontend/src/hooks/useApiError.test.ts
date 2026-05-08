import { renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ApiError } from "@/api/client";
import { useApiError } from "@/hooks/useApiError";

describe("useApiError", () => {
  it("returns null message when error is null", () => {
    const { result } = renderHook(() => useApiError(null));
    expect(result.current.message).toBeNull();
  });

  it("maps known backend code to friendly Chinese message", () => {
    const err = new ApiError("POND_NOT_FOUND", "raw msg", 404);
    const { result } = renderHook(() => useApiError(err));
    expect(result.current.message).toBe("找不到指定的養殖池");
  });

  it("falls back to original message for unmapped code", () => {
    const err = new ApiError("UNKNOWN_CODE_XYZ", "原始訊息", 400);
    const { result } = renderHook(() => useApiError(err));
    expect(result.current.message).toBe("原始訊息");
  });
});
