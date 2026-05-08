import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { RangeTabs } from "@/components/ui/RangeTabs";

describe("RangeTabs", () => {
  it("marks active option with aria-current=page", () => {
    render(<RangeTabs value="24h" onChange={() => undefined} />);
    expect(screen.getByRole("tab", { name: "24h" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("tab", { name: "1h" })).not.toHaveAttribute("aria-current");
    expect(screen.getByRole("tab", { name: "7d" })).not.toHaveAttribute("aria-current");
  });

  it("calls onChange with new value on click", async () => {
    const onChange = vi.fn();
    const user = userEvent.setup();
    render(<RangeTabs value="24h" onChange={onChange} />);
    await user.click(screen.getByRole("tab", { name: "7d" }));
    expect(onChange).toHaveBeenCalledWith("7d");
  });
});
