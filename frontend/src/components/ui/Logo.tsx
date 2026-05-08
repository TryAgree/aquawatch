import { cn } from "@/lib/cn";

/**
 * AquaWatch logo（T3.5）：簡單浪線 + 文字組合（D3=A）。
 *
 * 浪線用單一 SVG path（cubic Bézier）+ accent-primary 色，與 sticky nav
 * logo 區位置吻合。文字部分由呼叫端自加（保持與 Header 字型一致）。
 *
 * 取代原本 🌊 emoji（T3.1.2 inline TODO 留下的暫位）。
 */
interface LogoProps {
  className?: string;
}

export function LogoMark({ className }: LogoProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={cn("w-5 h-5", className)}
      aria-hidden="true"
    >
      {/* 兩條疊浪：上層較細、下層較粗、配 accent-primary 與 accent-glow 雙色 */}
      <path
        d="M2 9 C 5 6, 8 12, 12 9 S 19 6, 22 9"
        stroke="var(--accent-glow)"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
      <path
        d="M2 14 C 5 11, 8 17, 12 14 S 19 11, 22 14"
        stroke="var(--accent-primary)"
        strokeWidth="2"
        strokeLinecap="round"
      />
      <path
        d="M2 19 C 5 16, 8 22, 12 19 S 19 16, 22 19"
        stroke="var(--accent-primary)"
        strokeWidth="1.5"
        strokeLinecap="round"
        opacity="0.5"
      />
    </svg>
  );
}
