import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as alertsApi from "@/api/alerts";
import * as pondsApi from "@/api/ponds";
import * as readingsApi from "@/api/readings";
import * as statusApi from "@/api/status";
import { PondDetail } from "@/pages/PondDetail";
import { useAlertsStore } from "@/stores/alertsStore";
import { usePondsStore } from "@/stores/pondsStore";
import type { LatestResponse, PondRead, ReadingRead } from "@/types/api";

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

const LATEST: LatestResponse = {
  pond_id: 1,
  measured_at: "2026-05-08T12:00:00+00:00",
  metrics: { do_mg_l: 5.83, ph: 7.92, temp_c: 28.4 },
  status: { level: "normal", do_trend: "stable", predicted_do_30min: null, warnings: [] },
};

const READINGS: ReadingRead[] = Array.from({ length: 6 }, (_, i) => ({
  id: i + 1,
  pond_id: 1,
  measured_at: new Date(2026, 4, 8, i * 4).toISOString(),
  do_mg_l: 5 + i * 0.2,
  ph: 7.9,
  temp_c: 28.0 + i * 0.1,
  salinity_ppt: null,
  source: "manual" as const,
}));

const wrap = (initialUrl: string) => (
  <MemoryRouter initialEntries={[initialUrl]}>
    <Routes>
      <Route path="/pond/:id" element={<PondDetail />} />
    </Routes>
  </MemoryRouter>
);

describe("PondDetail", () => {
  beforeEach(() => {
    usePondsStore.setState({ ponds: [POND], activePondId: 1, isLoading: false, error: null });
    useAlertsStore.setState({ openAlerts: [], isLoading: false, error: null });
    vi.spyOn(pondsApi, "listPonds").mockResolvedValue([POND]);
    vi.spyOn(alertsApi, "listAlerts").mockResolvedValue([]);
    vi.spyOn(statusApi, "getPondLatest").mockResolvedValue(LATEST);
    vi.spyOn(readingsApi, "listReadings").mockResolvedValue(READINGS);
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("calls latest + readings + alerts on mount", async () => {
    render(wrap("/pond/1?range=24h"));
    await waitFor(() => {
      expect(statusApi.getPondLatest).toHaveBeenCalledWith(1, expect.any(AbortSignal));
      expect(readingsApi.listReadings).toHaveBeenCalledWith(
        1,
        { range: "24h" },
        expect.any(AbortSignal),
      );
      expect(alertsApi.listAlerts).toHaveBeenCalledWith({ status: "open" });
    });
  });

  it("renders pond name + DO value from latest", async () => {
    render(wrap("/pond/1?range=24h"));
    await waitFor(() => {
      // pond name shown both in Header tab and main h1; getAllByText 取得至少一個
      expect(screen.getAllByText("A 池").length).toBeGreaterThanOrEqual(1);
    });
    await waitFor(() => {
      // DO 大數值（MetricDisplay 內 span）；可能與 MetricChart "DO 5.83" 的文字共存，用 getAllByText
      expect(screen.getAllByText("5.83").length).toBeGreaterThanOrEqual(1);
    });
  });

  it("changes range when tab clicked → refetches readings with new range", async () => {
    render(wrap("/pond/1?range=24h"));
    await waitFor(() => {
      expect(readingsApi.listReadings).toHaveBeenCalled();
    });
    const user = userEvent.setup();
    await user.click(screen.getByRole("tab", { name: "7d" }));
    await waitFor(() => {
      expect(readingsApi.listReadings).toHaveBeenCalledWith(
        1,
        { range: "7d" },
        expect.any(AbortSignal),
      );
    });
  });

  it("shows invalid id error for non-numeric param", () => {
    render(
      <MemoryRouter initialEntries={["/pond/abc"]}>
        <Routes>
          <Route path="/pond/:id" element={<PondDetail />} />
        </Routes>
      </MemoryRouter>,
    );
    expect(screen.getByText("無效的 pond id")).toBeInTheDocument();
  });
});
