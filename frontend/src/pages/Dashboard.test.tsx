/**
 * Dashboard smoke test：mount 時呼叫 store load actions，URL ?pond=N 同步 active pond。
 *
 * Mock 整 api 層；不打真實 backend。
 */
import { render, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as alertsApi from "@/api/alerts";
import * as pondsApi from "@/api/ponds";
import * as readingsApi from "@/api/readings";
import * as statusApi from "@/api/status";
import { Dashboard } from "@/pages/Dashboard";
import { useAlertsStore } from "@/stores/alertsStore";
import { usePondsStore } from "@/stores/pondsStore";
import type { LatestResponse, PondRead, ReadingRead } from "@/types/api";

const PONDS: PondRead[] = [
  {
    id: 1,
    user_id: 1,
    name: "A 池",
    species: "white_shrimp",
    volume_m3: 100,
    stocked_at: "2026-03-01",
    stocking_density: 50,
    status: "active",
    created_at: "2026-05-01T00:00:00+00:00",
  },
  {
    id: 2,
    user_id: 1,
    name: "B 池",
    species: "tilapia",
    volume_m3: 80,
    stocked_at: "2026-04-01",
    stocking_density: 30,
    status: "active",
    created_at: "2026-05-01T00:00:00+00:00",
  },
];

const LATEST: LatestResponse = {
  pond_id: 1,
  measured_at: "2026-05-08T12:00:00+00:00",
  metrics: { do_mg_l: 5.83, ph: 8.04, temp_c: 28.2 },
  status: { level: "normal", do_trend: "stable", predicted_do_30min: null, warnings: [] },
};

const READINGS: ReadingRead[] = Array.from({ length: 8 }, (_, i) => ({
  id: i + 1,
  pond_id: 1,
  measured_at: "2026-05-08T11:00:00+00:00",
  do_mg_l: 5 + i * 0.1,
  ph: 8.0,
  temp_c: 28.0,
  salinity_ppt: null,
  source: "manual" as const,
}));

describe("Dashboard", () => {
  beforeEach(() => {
    usePondsStore.setState({ ponds: [], activePondId: null, isLoading: false, error: null });
    useAlertsStore.setState({ openAlerts: [], isLoading: false, error: null });
    vi.spyOn(pondsApi, "listPonds").mockResolvedValue(PONDS);
    vi.spyOn(alertsApi, "listAlerts").mockResolvedValue([]);
    vi.spyOn(statusApi, "getPondLatest").mockResolvedValue(LATEST);
    vi.spyOn(readingsApi, "listReadings").mockResolvedValue(READINGS);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("calls loadPonds + loadOpenAlerts on mount", async () => {
    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <Dashboard />
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(pondsApi.listPonds).toHaveBeenCalled();
      expect(alertsApi.listAlerts).toHaveBeenCalledWith({ status: "open" });
    });
  });

  it("uses URL ?pond=N to set active pond when valid", async () => {
    render(
      <MemoryRouter initialEntries={["/dashboard?pond=2"]}>
        <Dashboard />
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(usePondsStore.getState().activePondId).toBe(2);
    });
  });

  it("falls back to ponds[0] when URL has no pond param", async () => {
    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <Dashboard />
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(usePondsStore.getState().activePondId).toBe(1);
    });
  });
});
