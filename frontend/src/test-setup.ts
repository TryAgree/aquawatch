import "@testing-library/jest-dom/vitest";
import { afterEach } from "vitest";
import { cleanup } from "@testing-library/react";

// 每個 test 完跑 cleanup，避免 DOM 殘留干擾下一個 test
afterEach(() => {
  cleanup();
});
