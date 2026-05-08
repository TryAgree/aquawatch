import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MetricChart, type MetricChartDataPoint } from "@/components/charts/MetricChart";

const SAMPLE: MetricChartDataPoint[] = Array.from({ length: 6 }, (_, i) => ({
  measured_at: new Date(2026, 4, 8, i * 4).toISOString(),
  value: 5 + i * 0.5,
}));

describe("MetricChart", () => {
  it("renders DO last-point label (chart-do color)", () => {
    const { container } = render(<MetricChart data={SAMPLE} metric="do" />);
    // Last point annotation 用 inline style color；HTML 內含 --chart-do
    expect(container.innerHTML).toContain("--chart-do");
  });

  it("renders pH last-point label uses --chart-ph (T3.4 token gate)", () => {
    const { container } = render(<MetricChart data={SAMPLE} metric="ph" />);
    expect(container.innerHTML).toContain("--chart-ph");
  });

  it("renders Temp last-point label uses --chart-temp (T3.4 token gate)", () => {
    const { container } = render(<MetricChart data={SAMPLE} metric="temp" />);
    expect(container.innerHTML).toContain("--chart-temp");
  });

  it("shows critical zone for DO by default; not for pH/Temp", () => {
    const { container: doContainer } = render(<MetricChart data={SAMPLE} metric="do" />);
    expect(doContainer.innerHTML).toContain("239, 68, 68");

    const { container: phContainer } = render(<MetricChart data={SAMPLE} metric="ph" />);
    expect(phContainer.innerHTML).not.toContain("239, 68, 68");
  });

  it("displays last-value text formatted with metric label and 2 decimals", () => {
    const { getByText } = render(<MetricChart data={SAMPLE} metric="do" />);
    // SAMPLE 最後一筆 value = 5 + 5*0.5 = 7.5
    expect(getByText("DO 7.50")).toBeInTheDocument();
  });

  it("shows error card when error prop set", () => {
    const { getByText } = render(
      <MetricChart data={SAMPLE} metric="do" error="讀取失敗" />,
    );
    expect(getByText("讀取失敗")).toBeInTheDocument();
  });

  it("shows insufficient-data message when data has < 2 points", () => {
    const { getByText } = render(<MetricChart data={[]} metric="do" />);
    expect(getByText(/尚無足夠讀數/)).toBeInTheDocument();
  });
});
