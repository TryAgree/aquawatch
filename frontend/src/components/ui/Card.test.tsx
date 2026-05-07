import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Card } from "@/components/ui/Card";

describe("Card", () => {
  it("renders children", () => {
    render(<Card>Hello AquaWatch</Card>);
    expect(screen.getByText("Hello AquaWatch")).toBeInTheDocument();
  });

  it("merges custom className with base classes", () => {
    render(<Card className="custom-marker">x</Card>);
    const node = screen.getByText("x");
    expect(node.className).toContain("custom-marker");
    // 基礎樣式仍套用
    expect(node.className).toContain("bg-bg-elevated");
    expect(node.className).toContain("rounded-lg");
  });
});
