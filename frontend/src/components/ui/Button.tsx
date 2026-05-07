import type { ButtonHTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/cn";

type ButtonVariant = "primary" | "ghost";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  children: ReactNode;
}

/**
 * 兩個 variant 的按鈕：
 * - primary：青綠 accent 底色，hover 變 glow（淺青綠）
 * - ghost：透明底 + subtle 邊框，hover 變 elevated 背景
 *
 * 動效：200ms ease-out（與 tokens.css 設定一致）。
 */
export function Button({
  variant = "primary",
  className,
  children,
  type = "button",
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      className={cn(
        "px-4 py-2 rounded-md font-medium transition-colors duration-200",
        "disabled:opacity-50 disabled:cursor-not-allowed",
        variant === "primary" && "bg-accent-primary text-bg-base hover:bg-accent-glow",
        variant === "ghost" && "border border-border-default text-text-primary hover:bg-bg-overlay",
        className,
      )}
      {...rest}
    >
      {children}
    </button>
  );
}
