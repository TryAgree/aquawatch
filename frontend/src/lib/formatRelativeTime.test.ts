import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { formatRelativeTime } from "@/lib/formatRelativeTime";

describe("formatRelativeTime", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-05-08T12:00:00Z"));
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it.each([
    ["2026-05-08T11:59:55Z", "剛剛"],
    ["2026-05-08T11:59:30Z", "30 秒前"],
    ["2026-05-08T11:55:00Z", "5 分鐘前"],
    ["2026-05-08T10:00:00Z", "2 小時前"],
    ["2026-05-06T12:00:00Z", "2 天前"],
    ["2026-05-08T12:00:01Z", "剛剛"], // future / clock drift fallback
  ])("formats %s as %s", (timestamp, expected) => {
    expect(formatRelativeTime(timestamp)).toBe(expected);
  });
});
