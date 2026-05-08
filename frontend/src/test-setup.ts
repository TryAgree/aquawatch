import "@testing-library/jest-dom/vitest";
import { cloneElement, isValidElement, type ReactElement } from "react";
import { afterEach, vi } from "vitest";
import { cleanup } from "@testing-library/react";

// 每個 test 完跑 cleanup，避免 DOM 殘留干擾下一個 test
afterEach(() => {
  cleanup();
});

// ---------------------------------------------------------------------------
// Recharts ResponsiveContainer mock（T3.4）
//
// jsdom 量到 width=0 / height=0 時 ResponsiveContainer 不傳 dimensions 給 child，
// LineChart 也就不渲染 SVG。Mock 改為 clone child 並注入固定 width/height props
// （Recharts 3.x：LineChart 在拿到 width/height 後會直接渲染 SVG 不依賴 RO）。
// ---------------------------------------------------------------------------
vi.mock("recharts", async () => {
  const actual = await vi.importActual<typeof import("recharts")>("recharts");
  return {
    ...actual,
    ResponsiveContainer: ({ children }: { children: ReactElement }) => {
      if (!isValidElement(children)) return null;
      return cloneElement(children as ReactElement<{ width?: number; height?: number }>, {
        width: 600,
        height: 300,
      });
    },
  };
});
