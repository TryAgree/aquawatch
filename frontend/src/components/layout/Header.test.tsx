import type { ReactNode } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { Header } from "@/components/layout/Header";

const PONDS = [
  { id: 1, name: "A 池" },
  { id: 2, name: "B 池" },
  { id: 3, name: "C 池" },
];

const wrap = (children: ReactNode) => <MemoryRouter>{children}</MemoryRouter>;

describe("Header", () => {
  it("renders logo, pond tabs, bell with badge", () => {
    render(
      wrap(
        <Header
          ponds={PONDS}
          activePondId={1}
          openAlertsCount={2}
          onSelectPond={() => undefined}
        />,
      ),
    );

    // Logo + AquaWatch text
    expect(screen.getByText("AquaWatch")).toBeInTheDocument();

    // Desktop nav has 3 ponds + 警報 link
    // Mobile dropdown also has them, but desktop is `md:flex` and mobile is `details`.
    // 用 getAllByRole 取所有 tab 觸發；至少 3 個（每池 1 desktop button + 1 mobile menu item）
    expect(screen.getAllByRole("button", { name: "A 池" }).length).toBeGreaterThanOrEqual(1);

    // Bell link with badge "2"
    const bell = screen.getByRole("link", { name: /Notifications/ });
    expect(bell.textContent).toContain("2");
  });

  it("active pond tab has aria-current=page (desktop)", () => {
    render(
      wrap(
        <Header
          ponds={PONDS}
          activePondId={2}
          openAlertsCount={0}
          onSelectPond={() => undefined}
        />,
      ),
    );

    // Desktop active tab：3 個 button + 警報 link 都帶有 aria-current 條件
    const allBTabs = screen.getAllByRole("button", { name: "B 池" });
    expect(allBTabs.some((el) => el.getAttribute("aria-current") === "page")).toBe(true);

    const allATabs = screen.getAllByRole("button", { name: "A 池" });
    expect(allATabs.every((el) => el.getAttribute("aria-current") !== "page")).toBe(true);
  });

  it("calls onSelectPond with id when desktop tab clicked", async () => {
    const onSelect = vi.fn();
    const user = userEvent.setup();
    render(
      wrap(<Header ponds={PONDS} activePondId={1} openAlertsCount={0} onSelectPond={onSelect} />),
    );
    // 取第一個 C 池 button（desktop tab）
    const [firstCTab] = screen.getAllByRole("button", { name: "C 池" });
    if (firstCTab === undefined) throw new Error("C 池 tab not rendered");
    await user.click(firstCTab);
    expect(onSelect).toHaveBeenCalledWith(3);
  });

  it("badge formats as 9+ when openAlertsCount > 9", () => {
    render(
      wrap(
        <Header
          ponds={PONDS}
          activePondId={1}
          openAlertsCount={42}
          onSelectPond={() => undefined}
        />,
      ),
    );
    const bell = screen.getByRole("link", { name: /Notifications \(42 open\)/ });
    expect(bell.textContent).toContain("9+");
    expect(bell.textContent).not.toContain("42");
  });

  it("renders 警報 link with active state when alertsActive=true", () => {
    render(
      wrap(
        <Header
          ponds={PONDS}
          activePondId={null}
          openAlertsCount={0}
          onSelectPond={() => undefined}
          alertsActive
        />,
      ),
    );
    // 警報 link 在 desktop nav + mobile menu，至少一個帶 aria-current="page"
    const alertLinks = screen.getAllByRole("link", { name: "警報" });
    expect(alertLinks.some((el) => el.getAttribute("aria-current") === "page")).toBe(true);
  });
});
