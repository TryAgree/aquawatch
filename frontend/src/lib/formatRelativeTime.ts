/**
 * 把 ISO 8601 timestamp 轉相對時間（中文）。
 *
 * T3.3 用於 MetricChart last point label —— polling 是隱形的，
 * 「30 秒前 / 1 分鐘前」讓使用者「看到」系統在活著。
 *
 * 約定：時間戳預期為 backend ReadDatetime（含 tz suffix；T2.6.1 守護），
 * 直接 `new Date()` 解析不會踩跨時區陷阱。
 */
export function formatRelativeTime(timestamp: string): string {
  const seconds = (Date.now() - new Date(timestamp).getTime()) / 1000;
  if (seconds < 0) return "剛剛"; // 容錯：時鐘漂移
  if (seconds < 30) return "剛剛";
  if (seconds < 60) return `${String(Math.floor(seconds))} 秒前`;
  if (seconds < 3600) return `${String(Math.floor(seconds / 60))} 分鐘前`;
  if (seconds < 86400) return `${String(Math.floor(seconds / 3600))} 小時前`;
  return `${String(Math.floor(seconds / 86400))} 天前`;
}
