/**
 * PondCard — Dashboard 真實版（T3.3 → T3.4 啟用 Link 導航）。
 *
 * 純 dumb 元件：所有資料由 props 注入，不自己 fetch。
 * 視覺契約見 frontend/MODULE.md「Pond Card 設計規則」。
 *
 * T3.4 升級：整張 Card 包進 `<Link to="/pond/{id}">`：
 * - hover bg-overlay 微亮
 * - focus-visible ring（強化 #4：鍵盤導航顯示，滑鼠點擊不出現多餘 ring）
 * - keyboard tab/Enter 由 Link 自帶
 */
import { Link } from "react-router-dom";

import { DropSparkline } from "@/components/ui/DropSparkline";
import { Card } from "@/components/ui/Card";
import { StatusDot } from "@/components/ui/StatusDot";
import { cn } from "@/lib/cn";
import type { AlertLevel, AlertRead, LatestResponse, PondRead } from "@/types/api";

interface PondCardProps {
  pond: PondRead;
  /** 池的最新讀數 + status 區塊；無讀數時為 null。 */
  latest: LatestResponse | null;
  /** 該池當前 open alerts（已過濾）。 */
  openAlerts: AlertRead[];
  /** 該池 sparkline 8 點 do_mg_l；資料不足時為 null（顯示空 sparkline 槽位）。 */
  sparklineData: number[] | null;
}

/** AlertLevel 嚴重度排序：critical=2, warning=1, info=0 */
const LEVEL_RANK: Record<AlertLevel, number> = {
  info: 0,
  warning: 1,
  critical: 2,
};

/** 取最嚴重的 alert，平手取最早 trigger（持續時間最長）。 */
function pickHighestSeverity(alerts: AlertRead[]): AlertRead | null {
  if (alerts.length === 0) return null;
  return [...alerts].sort((a, b) => {
    const rankDiff = LEVEL_RANK[b.level] - LEVEL_RANK[a.level];
    if (rankDiff !== 0) return rankDiff;
    return new Date(a.triggered_at).getTime() - new Date(b.triggered_at).getTime();
  })[0] ?? null;
}

/** "持續 12 分鐘" / "持續 1 小時 5 分鐘"。<1 分鐘顯示 "剛觸發"。 */
function formatDuration(triggeredAt: string): string {
  const seconds = (Date.now() - new Date(triggeredAt).getTime()) / 1000;
  if (seconds < 60) return "剛觸發";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `持續 ${String(minutes)} 分鐘`;
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  return mins === 0 ? `持續 ${String(hours)} 小時` : `持續 ${String(hours)} 小時 ${String(mins)} 分鐘`;
}

const TREND_LABEL: Record<"rising" | "falling" | "stable", string> = {
  rising: "↑ rising",
  falling: "↓ falling",
  stable: "→ stable",
};

export function PondCard({ pond, latest, openAlerts, sparklineData }: PondCardProps) {
  const status = latest?.status.level ?? "normal";
  const doMgL = latest?.metrics.do_mg_l ?? null;
  const ph = latest?.metrics.ph ?? null;
  const temp = latest?.metrics.temp_c ?? null;
  const trendKey = latest?.status.do_trend ?? null;

  const topAlert = pickHighestSeverity(openAlerts);
  const alertText =
    topAlert !== null ? `${topAlert.category} · ${formatDuration(topAlert.triggered_at)}` : null;

  return (
    <Link
      to={`/pond/${String(pond.id)}`}
      aria-label={`查看 ${pond.name} 詳情`}
      className={cn(
        "block rounded-lg",
        // 強化 #4：focus-visible 只在鍵盤導航時顯示，滑鼠點擊不出現多餘 ring
        "focus:outline-none focus-visible:ring-2",
        "focus-visible:ring-accent-primary focus-visible:ring-offset-2",
        "focus-visible:ring-offset-bg-base",
      )}
    >
      <Card className="relative cursor-pointer hover:bg-bg-overlay transition-colors">
      {status !== "normal" && (
        <div
          className={cn(
            "absolute left-0 top-0 bottom-0 w-[2px] rounded-l-lg",
            status === "critical" && "bg-status-critical",
            status === "warning" && "bg-status-warning",
          )}
        />
      )}

      <div className="flex items-center gap-2 mb-1">
        <StatusDot level={status} pulse={status === "critical"} />
        <h3 className="font-semibold text-base">{pond.name}</h3>
      </div>
      <div className="text-xs text-text-tertiary mb-4">
        {pond.species} · {pond.volume_m3.toFixed(0)} m³
      </div>

      {/* DO 主數值 + 趨勢 + sparkline（三狀態都顯示） */}
      <div className="mb-4">
        <div className="text-xs text-text-tertiary mb-1">DO (mg/L)</div>
        <div className="flex items-baseline gap-2">
          <span
            className={cn(
              "text-3xl num font-semibold",
              status === "critical" && "text-status-critical",
              status === "warning" && "text-status-warning",
              status === "normal" && "text-text-primary",
            )}
          >
            {doMgL !== null ? doMgL.toFixed(2) : "--"}
          </span>
          {trendKey !== null && (
            <span
              className={cn(
                "text-xs num",
                status === "normal" && "text-status-normal",
                status === "warning" && "text-status-warning",
                status === "critical" && "text-status-critical",
              )}
            >
              {TREND_LABEL[trendKey]}
            </span>
          )}
        </div>
        <div className="mt-2 h-5">
          {sparklineData !== null && sparklineData.length >= 2 ? (
            <DropSparkline data={sparklineData} level={status} />
          ) : (
            // 占位空槽：保持 Card 高度穩定（避免有/無 sparkline 時抖動）
            <div className="h-full" />
          )}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 text-xs mb-3">
        <div>
          <div className="text-text-tertiary mb-0.5">pH</div>
          <div className="num text-text-primary">{ph !== null ? ph.toFixed(2) : "--"}</div>
        </div>
        <div>
          <div className="text-text-tertiary mb-0.5">Temp (°C)</div>
          <div className="num text-text-primary">{temp !== null ? temp.toFixed(1) : "--"}</div>
        </div>
      </div>

      {alertText !== null && (
        <div className="pt-3 border-t border-border-subtle">
          <code
            className={cn(
              "text-[11px] num",
              status === "critical" && "text-status-critical",
              status === "warning" && "text-status-warning",
            )}
          >
            {alertText}
          </code>
        </div>
      )}
      </Card>
    </Link>
  );
}
