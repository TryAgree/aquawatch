import { renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { useNewAlertsToast } from "@/hooks/useNewAlertsToast";
import { useAlertsStore } from "@/stores/alertsStore";
import { usePondsStore } from "@/stores/pondsStore";
import type { AlertRead, PondRead } from "@/types/api";

vi.mock("sonner", () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
  },
}));

import { toast } from "sonner";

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

const makeAlert = (id: number, level: AlertRead["level"]): AlertRead => ({
  id,
  pond_id: 1,
  level,
  category: "do_critical",
  message: "test",
  metric_snapshot: {},
  triggered_at: new Date().toISOString(),
  resolved_at: null,
});

describe("useNewAlertsToast", () => {
  beforeEach(() => {
    usePondsStore.setState({ ponds: [POND], activePondId: 1, isLoading: false, error: null });
    useAlertsStore.setState({ openAlerts: [], isLoading: false, error: null });
    vi.clearAllMocks();
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("does NOT toast on initial load (silence baseline)", () => {
    useAlertsStore.setState({ openAlerts: [makeAlert(1, "critical")] });
    renderHook(() => {
      useNewAlertsToast();
    });
    expect(toast.error).not.toHaveBeenCalled();
    expect(toast.warning).not.toHaveBeenCalled();
  });

  it("triggers toast.error with 8000ms duration for new critical alert", () => {
    const { rerender } = renderHook(() => {
      useNewAlertsToast();
    });
    // baseline 已記錄空 set
    useAlertsStore.setState({ openAlerts: [makeAlert(2, "critical")] });
    rerender();
    expect(toast.error).toHaveBeenCalledWith(
      expect.stringContaining("A 池"),
      expect.objectContaining({ duration: 8000 }),
    );
  });

  it("triggers toast.warning with 5000ms duration for new warning alert", () => {
    const { rerender } = renderHook(() => {
      useNewAlertsToast();
    });
    useAlertsStore.setState({ openAlerts: [makeAlert(3, "warning")] });
    rerender();
    expect(toast.warning).toHaveBeenCalledWith(
      expect.stringContaining("A 池"),
      expect.objectContaining({ duration: 5000 }),
    );
  });

  it("does NOT toast for info level (noise control)", () => {
    const { rerender } = renderHook(() => {
      useNewAlertsToast();
    });
    useAlertsStore.setState({ openAlerts: [makeAlert(4, "info")] });
    rerender();
    expect(toast.error).not.toHaveBeenCalled();
    expect(toast.warning).not.toHaveBeenCalled();
  });
});
