import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as alertsApi from "@/api/alerts";
import { ApiError } from "@/api/client";
import { useAlertsStore } from "@/stores/alertsStore";
import type { AlertRead } from "@/types/api";

const fakeAlert = (id: number): AlertRead => ({
  id,
  pond_id: 1,
  level: "critical",
  category: "do_critical",
  message: "DO 過低",
  metric_snapshot: { do_mg_l: 2.5 },
  triggered_at: "2026-05-08T00:00:00+00:00",
  resolved_at: null,
});

describe("alertsStore", () => {
  beforeEach(() => {
    useAlertsStore.setState({ openAlerts: [], isLoading: false, error: null });
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("loadOpenAlerts fetches with status=open", async () => {
    const spy = vi.spyOn(alertsApi, "listAlerts").mockResolvedValue([fakeAlert(1)]);

    await useAlertsStore.getState().loadOpenAlerts();

    expect(spy).toHaveBeenCalledWith({ status: "open" });
    expect(useAlertsStore.getState().openAlerts).toHaveLength(1);
  });

  it("resolveAlertById removes alert from list on success", async () => {
    useAlertsStore.setState({ openAlerts: [fakeAlert(1), fakeAlert(2)] });
    vi.spyOn(alertsApi, "resolveAlert").mockResolvedValue(fakeAlert(1));

    await useAlertsStore.getState().resolveAlertById(1);

    const ids = useAlertsStore.getState().openAlerts.map((a) => a.id);
    expect(ids).toEqual([2]);
  });

  it("resolveAlertById keeps alert in list on failure and stores error", async () => {
    useAlertsStore.setState({ openAlerts: [fakeAlert(1)] });
    vi.spyOn(alertsApi, "resolveAlert").mockRejectedValue(new ApiError("HTTP_500", "boom", 500));

    await useAlertsStore.getState().resolveAlertById(1);

    expect(useAlertsStore.getState().openAlerts).toHaveLength(1);
    expect(useAlertsStore.getState().error?.code).toBe("HTTP_500");
  });
});
