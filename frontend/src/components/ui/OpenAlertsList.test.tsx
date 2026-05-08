import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ApiError } from "@/api/client";
import { OpenAlertsList } from "@/components/ui/OpenAlertsList";
import type { AlertRead } from "@/types/api";

const fakeAlert = (id: number, level: AlertRead["level"] = "warning"): AlertRead => ({
  id,
  pond_id: 1,
  level,
  category: "do_warning",
  message: "test alert",
  metric_snapshot: {},
  triggered_at: new Date(Date.now() - 60_000).toISOString(),
  resolved_at: null,
});

describe("OpenAlertsList", () => {
  it("shows empty state when no alerts", () => {
    render(<OpenAlertsList alerts={[]} onResolve={() => Promise.resolve()} />);
    expect(screen.getByText(/目前無未處理警報/)).toBeInTheDocument();
  });

  it("calls onResolve when resolve button clicked", async () => {
    const onResolve = vi.fn().mockResolvedValue(undefined);
    const user = userEvent.setup();
    render(<OpenAlertsList alerts={[fakeAlert(1)]} onResolve={onResolve} />);
    await user.click(screen.getByRole("button", { name: "標記已處理" }));
    await waitFor(() => {
      expect(onResolve).toHaveBeenCalledWith(1);
    });
  });

  it("shows inline error when onResolve rejects (D4=B inline error)", async () => {
    const onResolve = vi.fn().mockRejectedValue(new ApiError("HTTP_500", "boom", 500));
    const user = userEvent.setup();
    render(<OpenAlertsList alerts={[fakeAlert(1)]} onResolve={onResolve} />);
    await user.click(screen.getByRole("button", { name: "標記已處理" }));
    // Inline error appears in the same Card
    await waitFor(() => {
      expect(screen.getByText(/標記失敗|伺服器錯誤/)).toBeInTheDocument();
    });
    // Button changes to 重試
    expect(screen.getByRole("button", { name: "重試" })).toBeInTheDocument();
  });
});
