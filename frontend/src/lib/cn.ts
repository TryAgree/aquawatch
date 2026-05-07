/**
 * 最簡 className 合併 helper（T3.1 用）。
 *
 * 過濾 falsy 值後 join。不處理 Tailwind class 衝突。
 *
 * TODO(T3.3): 引入 shadcn 時改用 clsx + tailwind-merge（處理
 * class 衝突，例如 `p-2` 與 `p-4` 同時出現時保留後者）。
 */
export function cn(...classes: (string | false | undefined | null)[]): string {
  return classes.filter(Boolean).join(" ");
}
