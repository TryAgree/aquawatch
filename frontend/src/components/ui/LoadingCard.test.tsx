import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ErrorCard } from "@/components/ui/ErrorCard";
import { LoadingCard } from "@/components/ui/LoadingCard";

describe("LoadingCard", () => {
  it("uses animate-pulse + has rounded-xl skeleton bar (--radius-xl token usage point)", () => {
    const { container } = render(<LoadingCard rows={3} />);
    // animate-pulse on Card container
    expect(container.querySelector(".animate-pulse")).not.toBeNull();
    // rounded-xl bar — T3.3 audit gate：--radius-xl 第二處使用點
    expect(container.querySelector(".rounded-xl")).not.toBeNull();
  });

  it("renders requested number of rows (rows=5 → main + 4 extra bars)", () => {
    // rows prop 控制額外灰條數量；最少有 header + subtitle + main 3 個固定 bar
    const { container } = render(<LoadingCard rows={5} />);
    const bars = container.querySelectorAll("div.h-3, div.h-4, div.h-8");
    // 3 fixed + 4 extra (rows-1) = 7 minimum
    expect(bars.length).toBeGreaterThanOrEqual(7);
  });
});

describe("ErrorCard", () => {
  it("displays error message", () => {
    const { getByText } = render(<ErrorCard message="網路連線異常" />);
    expect(getByText("網路連線異常")).toBeInTheDocument();
  });

  it("does not show retry button when onRetry is omitted", () => {
    const { queryByText } = render(<ErrorCard message="x" />);
    expect(queryByText("重試")).toBeNull();
  });

  it("renders retry button when onRetry is provided", () => {
    const { getByText } = render(<ErrorCard message="x" onRetry={() => undefined} />);
    expect(getByText("重試")).toBeInTheDocument();
  });
});
