import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { AlertListItem } from "@/components/ui/AlertListItem";
import type { AlertRead } from "@/types/api";

const ALERT_OPEN: AlertRead = {
  id: 1,
  pond_id: 7,
  level: "critical",
  category: "do_critical",
  message: "DO 過低",
  metric_snapshot: {},
  triggered_at: new Date(Date.now() - 5 * 60_000).toISOString(),
  resolved_at: null,
};

describe("AlertListItem", () => {
  it("renders pond name when provided (alerts page mode)", () => {
    render(
      <AlertListItem alert={ALERT_OPEN} pondName="A 池" isResolving={false} error={null} />,
    );
    expect(screen.getByText("A 池")).toBeInTheDocument();
  });

  it("does not render resolve button for resolved alerts", () => {
    const resolved: AlertRead = { ...ALERT_OPEN, resolved_at: new Date().toISOString() };
    render(<AlertListItem alert={resolved} isResolving={false} error={null} />);
    expect(screen.queryByRole("button", { name: /標記已處理|重試/ })).toBeNull();
    expect(screen.getByText("已處理")).toBeInTheDocument();
  });

  it("calls onResolve callback when resolve button clicked", async () => {
    const onResolve = vi.fn();
    const user = userEvent.setup();
    render(
      <AlertListItem
        alert={ALERT_OPEN}
        isResolving={false}
        error={null}
        onResolve={onResolve}
      />,
    );
    await user.click(screen.getByRole("button", { name: "標記已處理" }));
    expect(onResolve).toHaveBeenCalled();
  });
});
