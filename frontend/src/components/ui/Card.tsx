import type { HTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/cn";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
}

/**
 * 基礎卡片容器：深色 elevated 背景 + subtle 邊框 + 8px 圓角 + 無陰影。
 *
 * 設計來源：Linear × 海洋監控（見 frontend/MODULE.md）。
 */
export function Card({ children, className, ...rest }: CardProps) {
  return (
    <div
      className={cn("bg-bg-elevated border border-border-subtle rounded-lg p-6", className)}
      {...rest}
    >
      {children}
    </div>
  );
}
