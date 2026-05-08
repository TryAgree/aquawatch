import type { ReactNode } from "react";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { PondCard } from "@/components/ui/PondCard";
import type { AlertRead, LatestResponse, PondRead } from "@/types/api";

const wrap = (children: ReactNode) => <MemoryRouter>{children}</MemoryRouter>;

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

const makeLatest = (level: "normal" | "warning" | "critical"): LatestResponse => ({
  pond_id: 1,
  measured_at: "2026-05-08T00:00:00+00:00",
  metrics: { do_mg_l: 5.83, ph: 8.04, temp_c: 28.2 },
  status: { level, do_trend: "stable", predicted_do_30min: null, warnings: [] },
});

const SPARK = [5.5, 5.6, 5.7, 5.6, 5.8, 5.7, 5.85, 5.83];

describe("PondCard", () => {
  it("renders pond name + DO value + sparkline for normal status", () => {
    render(
      wrap(
        <PondCard
          pond={POND}
          latest={makeLatest("normal")}
          openAlerts={[]}
          sparklineData={SPARK}
        />,
      ),
    );
    expect(screen.getByText("A 池")).toBeInTheDocument();
    expect(screen.getByText("5.83")).toBeInTheDocument();
    // sparkline svg with role img
    expect(screen.getByRole("img", { name: /stable/i })).toBeInTheDocument();
  });

  it("shows -- placeholders when latest is null", () => {
    render(wrap(<PondCard pond={POND} latest={null} openAlerts={[]} sparklineData={null} />));
    const placeholders = screen.getAllByText("--");
    expect(placeholders.length).toBeGreaterThanOrEqual(3);
  });

  it("renders critical indicator bar + alert text when status critical with open alert", () => {
    const alert: AlertRead = {
      id: 7,
      pond_id: 1,
      level: "critical",
      category: "do_critical",
      message: "DO 過低",
      metric_snapshot: {},
      triggered_at: new Date(Date.now() - 5 * 60_000).toISOString(),
      resolved_at: null,
    };
    const { container } = render(
      wrap(
        <PondCard
          pond={POND}
          latest={makeLatest("critical")}
          openAlerts={[alert]}
          sparklineData={SPARK}
        />,
      ),
    );
    // 有 left bar div with bg-status-critical
    expect(container.querySelector(".bg-status-critical")).not.toBeNull();
    // alert text 含 do_critical 類別 + 持續分鐘
    expect(screen.getByText(/do_critical/)).toBeInTheDocument();
    expect(screen.getByText(/持續 5 分鐘/)).toBeInTheDocument();
  });

  it("picks highest-severity alert when multiple open alerts present", () => {
    const warningAlert: AlertRead = {
      id: 1,
      pond_id: 1,
      level: "warning",
      category: "ph_abnormal",
      message: "",
      metric_snapshot: {},
      triggered_at: new Date(Date.now() - 60_000).toISOString(),
      resolved_at: null,
    };
    const criticalAlert: AlertRead = { ...warningAlert, id: 2, level: "critical", category: "do_critical" };
    render(
      wrap(
        <PondCard
          pond={POND}
          latest={makeLatest("critical")}
          openAlerts={[warningAlert, criticalAlert]}
          sparklineData={SPARK}
        />,
      ),
    );
    // critical 應贏：顯示 do_critical 而非 ph_abnormal
    expect(screen.getByText(/do_critical/)).toBeInTheDocument();
    expect(screen.queryByText(/ph_abnormal/)).toBeNull();
  });

  it("wraps content in Link to /pond/:id (T3.4 navigation)", () => {
    render(
      wrap(
        <PondCard
          pond={POND}
          latest={makeLatest("normal")}
          openAlerts={[]}
          sparklineData={SPARK}
        />,
      ),
    );
    const link = screen.getByRole("link", { name: /查看 A 池 詳情/ });
    expect(link).toHaveAttribute("href", "/pond/1");
  });
});
