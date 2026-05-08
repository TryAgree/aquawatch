import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("sonner", () => ({
  toast: { success: vi.fn(), error: vi.fn(), warning: vi.fn() },
}));

import { toast } from "sonner";

import * as alertsApi from "@/api/alerts";
import { ApiError } from "@/api/client";
import * as pondsApi from "@/api/ponds";
import { AlertsPage } from "@/pages/AlertsPage";
import { usePondsStore } from "@/stores/pondsStore";
import type { AlertRead, PondRead } from "@/types/api";

const POND: PondRead = {
  id: 1,
  user_id: 1,
  name: "A 池",
  species: "white_shrimp",
  volume_m3: 100,
  stocked_at: "2026-03-01",
  stocking_density: 50,
  status: "active",
  created_at: "2026-05-01T00:00:00+00:00",
};

const ALERT: AlertRead = {
  id: 1,
  pond_id: 1,
  level: "critical",
  category: "do_critical",
  message: "DO 過低",
  metric_snapshot: {},
  triggered_at: new Date(Date.now() - 60_000).toISOString(),
  resolved_at: null,
};

const wrap = (initialUrl: string) => (
  <MemoryRouter initialEntries={[initialUrl]}>
    <Routes>
      <Route path="/alerts" element={<AlertsPage />} />
    </Routes>
  </MemoryRouter>
);

describe("AlertsPage", () => {
  beforeEach(() => {
    usePondsStore.setState({ ponds: [POND], activePondId: 1, isLoading: false, error: null });
    vi.spyOn(pondsApi, "listPonds").mockResolvedValue([POND]);
    vi.spyOn(alertsApi, "listAlerts").mockResolvedValue([ALERT]);
    vi.clearAllMocks();
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("fetches alerts on mount with default filter (status=open)", async () => {
    render(wrap("/alerts"));
    await waitFor(() => {
      expect(alertsApi.listAlerts).toHaveBeenCalledWith(
        expect.objectContaining({ status: "open" }),
      );
    });
  });

  it("renders alert list items + pond name", async () => {
    render(wrap("/alerts"));
    await waitFor(() => {
      expect(screen.getByText("DO 過低")).toBeInTheDocument();
    });
    expect(screen.getAllByText("A 池").length).toBeGreaterThanOrEqual(1);
  });

  it("calls toast.success on successful resolve", async () => {
    vi.spyOn(alertsApi, "resolveAlert").mockResolvedValue({ ...ALERT, resolved_at: new Date().toISOString() });
    const user = userEvent.setup();
    render(wrap("/alerts"));
    await waitFor(() => {
      expect(screen.getByText("DO 過低")).toBeInTheDocument();
    });
    await user.click(screen.getByRole("button", { name: "標記已處理" }));
    await waitFor(() => {
      expect(toast.success).toHaveBeenCalledWith("已標記處理");
    });
  });

  it("calls toast.error on failed resolve", async () => {
    vi.spyOn(alertsApi, "resolveAlert").mockRejectedValue(
      new ApiError("HTTP_500", "boom", 500),
    );
    const user = userEvent.setup();
    render(wrap("/alerts"));
    await waitFor(() => {
      expect(screen.getByText("DO 過低")).toBeInTheDocument();
    });
    await user.click(screen.getByRole("button", { name: "標記已處理" }));
    await waitFor(() => {
      expect(toast.error).toHaveBeenCalled();
    });
  });
});
