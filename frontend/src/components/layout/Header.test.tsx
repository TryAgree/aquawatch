import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Header } from "@/components/layout/Header";

describe("Header", () => {
  it("renders logo, all pond tabs, and bell with badge count", () => {
    render(<Header activePondName="A 池" pondNames={["A 池", "B 池", "C 池"]} openAlertsCount={2} />);

    // Logo
    expect(screen.getByText("AquaWatch")).toBeInTheDocument();

    // 3 tabs
    expect(screen.getByRole("button", { name: "A 池" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "B 池" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "C 池" })).toBeInTheDocument();

    // Bell + badge：bell button 帶 aria-label，badge 文字 "2"
    const bell = screen.getByRole("button", { name: /Notifications/ });
    expect(bell).toBeInTheDocument();
    expect(bell.textContent).toContain("2");
  });

  it("marks active tab with aria-current=page; non-active tabs have no aria-current", () => {
    render(<Header activePondName="B 池" pondNames={["A 池", "B 池", "C 池"]} openAlertsCount={0} />);

    const activeTab = screen.getByRole("button", { name: "B 池" });
    const inactiveTab = screen.getByRole("button", { name: "A 池" });

    expect(activeTab).toHaveAttribute("aria-current", "page");
    expect(inactiveTab).not.toHaveAttribute("aria-current");

    // openAlertsCount=0 不顯示 badge：bell button 內無 "0" 字符
    const bell = screen.getByRole("button", { name: /Notifications/ });
    expect(bell.textContent).not.toContain("0");
  });
});
