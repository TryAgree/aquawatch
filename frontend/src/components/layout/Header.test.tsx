import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { Header } from "@/components/layout/Header";

const PONDS = [
  { id: 1, name: "A 池" },
  { id: 2, name: "B 池" },
  { id: 3, name: "C 池" },
];

describe("Header", () => {
  it("renders logo, all pond tabs, and bell with badge count", () => {
    render(
      <Header ponds={PONDS} activePondId={1} openAlertsCount={2} onSelectPond={() => undefined} />,
    );

    expect(screen.getByText("AquaWatch")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "A 池" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "B 池" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "C 池" })).toBeInTheDocument();

    const bell = screen.getByRole("button", { name: /Notifications/ });
    expect(bell).toBeInTheDocument();
    expect(bell.textContent).toContain("2");
  });

  it("marks active tab with aria-current=page; non-active tabs have no aria-current", () => {
    render(
      <Header ponds={PONDS} activePondId={2} openAlertsCount={0} onSelectPond={() => undefined} />,
    );

    expect(screen.getByRole("button", { name: "B 池" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("button", { name: "A 池" })).not.toHaveAttribute("aria-current");

    const bell = screen.getByRole("button", { name: /Notifications/ });
    expect(bell.textContent).not.toContain("0");
  });

  it("calls onSelectPond with id when tab clicked", async () => {
    const onSelect = vi.fn();
    const user = userEvent.setup();
    render(
      <Header ponds={PONDS} activePondId={1} openAlertsCount={0} onSelectPond={onSelect} />,
    );
    await user.click(screen.getByRole("button", { name: "C 池" }));
    expect(onSelect).toHaveBeenCalledWith(3);
  });

  it("formats badge as 9+ when openAlertsCount > 9", () => {
    render(
      <Header ponds={PONDS} activePondId={1} openAlertsCount={42} onSelectPond={() => undefined} />,
    );
    const bell = screen.getByRole("button", { name: /Notifications \(42 open\)/ });
    expect(bell.textContent).toContain("9+");
    expect(bell.textContent).not.toContain("42");
  });
});
