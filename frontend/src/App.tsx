import type { ReactNode } from "react";

import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DropSparkline } from "@/components/ui/DropSparkline";
import { StatusDot } from "@/components/ui/StatusDot";
import { cn } from "@/lib/cn";

// PondCard sparkline 種子資料（3 狀態各一組 8 點）。T3.2 起改從 readings API 讀。
const SPARK_NORMAL = [5.5, 5.6, 5.7, 5.6, 5.8, 5.7, 5.85, 5.83];
const SPARK_WARNING = [5.2, 5.0, 4.8, 4.5, 4.3, 4.1, 4.0, 3.91];
const SPARK_CRITICAL = [5.4, 5.0, 4.6, 4.0, 3.5, 3.1, 2.9, 2.74];

/**
 * T3.1.1 設計系統 showcase（refined）。
 *
 * 把所有 token + 自刻元件展示一次，方便阿恩 review 視覺方向是否符合
 * 「Linear × 海洋監控」設計定錨。三張 Card 對應 T3.3 真實 Dashboard
 * 樣貌（normal / warning / critical）；Chart Preview 對應 T3.4 視覺
 * 契約。確認後直接放行 T3.2-T3.4 照做。
 *
 * TODO(T3.3): 取代為 Dashboard route。
 */
function App() {
  return (
    <div className="min-h-screen">
      <div className="max-w-[1440px] mx-auto px-8 lg:px-12 py-12 lg:py-16">
        <Header />
        <ColorSwatches />
        <SpacingScale />
        <RadiusScale />
        <ElevationScale />
        <TypographySpec />
        <PondCardsMockup />
        <SparklinePatterns />
        <ChartPreview />
        <ButtonShowcase />
        <Footer />
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
function Section({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
}) {
  return (
    <section className="mb-16">
      <h2 className="text-lg font-semibold mb-1">{title}</h2>
      {subtitle && <p className="text-text-tertiary text-sm mb-4">{subtitle}</p>}
      {!subtitle && <div className="mb-4" />}
      {children}
    </section>
  );
}

function Header() {
  return (
    <header className="mb-16">
      <h1 className="text-3xl font-semibold tracking-tight mb-2">AquaWatch — Design System</h1>
      <p className="text-text-secondary text-sm">
        T3.1.1 refined. Verify visual direction (Linear × 海洋監控) before T3.2 開工。
      </p>
    </header>
  );
}

// ---------------------------------------------------------------------------
// Color tokens
// ---------------------------------------------------------------------------
const SWATCHES: { group: string; tokens: [string, string][] }[] = [
  {
    group: "Background",
    tokens: [
      ["--bg-base", "#0A0E1A"],
      ["--bg-elevated", "#111827"],
      ["--bg-overlay", "#1F2937"],
    ],
  },
  {
    group: "Borders",
    tokens: [
      ["--border-subtle", "#1F2937"],
      ["--border-default", "#374151"],
    ],
  },
  {
    group: "Text",
    tokens: [
      ["--text-primary", "#F9FAFB"],
      ["--text-secondary", "#9CA3AF"],
      ["--text-tertiary", "#6B7280"],
    ],
  },
  {
    group: "Accent (海洋青綠)",
    tokens: [
      ["--accent-primary", "#06B6D4"],
      ["--accent-glow", "#22D3EE"],
    ],
  },
  {
    group: "Status",
    tokens: [
      ["--status-normal", "#10B981"],
      ["--status-warning", "#F59E0B"],
      ["--status-warning-glow", "#FCD34D"],
      ["--status-critical", "#EF4444"],
      ["--status-critical-glow", "#FCA5A5"],
    ],
  },
  {
    group: "Charts",
    tokens: [
      ["--chart-do", "#06B6D4"],
      ["--chart-ph", "#A78BFA"],
      ["--chart-temp", "#FB923C"],
      ["--chart-grid", "#1F2937"],
    ],
  },
];

function ColorSwatches() {
  return (
    <Section title="Color Tokens">
      <div className="space-y-6">
        {SWATCHES.map((g) => (
          <div key={g.group}>
            <div className="text-xs uppercase tracking-wider text-text-tertiary mb-2">
              {g.group}
            </div>
            <div
              className="grid gap-3"
              style={{ gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))" }}
            >
              {g.tokens.map(([varName, hex]) => (
                <div
                  key={varName}
                  className="flex items-center gap-3 px-3 py-2 bg-bg-elevated border border-border-subtle rounded-md"
                >
                  <span
                    className="inline-block w-6 h-6 rounded border border-border-subtle shrink-0"
                    style={{ backgroundColor: `var(${varName})` }}
                  />
                  <div className="flex flex-col min-w-0">
                    <span className="text-xs num text-text-primary truncate">{varName}</span>
                    <span className="text-xs num text-text-tertiary">{hex}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </Section>
  );
}

// ---------------------------------------------------------------------------
// Spacing / Radius / Elevation scales（T3.1.1 新增）
// ---------------------------------------------------------------------------
const SPACING_TOKENS: { name: string; px: number }[] = [
  { name: "--space-1", px: 4 },
  { name: "--space-2", px: 8 },
  { name: "--space-3", px: 12 },
  { name: "--space-4", px: 16 },
  { name: "--space-6", px: 24 },
  { name: "--space-8", px: 32 },
  { name: "--space-12", px: 48 },
  { name: "--space-16", px: 64 },
];

function SpacingScale() {
  return (
    <Section title="Spacing Scale" subtitle="4px base，遞增展示。">
      <Card>
        <div className="space-y-2">
          {SPACING_TOKENS.map((t) => (
            <div key={t.name} className="flex items-center gap-4">
              <div
                className="h-3 bg-accent-primary rounded-sm"
                style={{ width: `${String(t.px)}px` }}
              />
              <span className="text-xs num text-text-tertiary w-32">
                {t.name} · {t.px}px
              </span>
            </div>
          ))}
        </div>
      </Card>
    </Section>
  );
}

const RADIUS_TOKENS: { name: string; class: string; px: string }[] = [
  { name: "--radius-sm", class: "rounded-sm", px: "4px" },
  { name: "--radius-md", class: "rounded-md", px: "6px" },
  { name: "--radius-lg", class: "rounded-lg", px: "8px" },
  { name: "--radius-xl", class: "rounded-xl", px: "12px" },
  { name: "--radius-full", class: "rounded-full", px: "9999px" },
];

function RadiusScale() {
  return (
    <Section title="Radius Scale" subtitle="預設 Card 用 lg (8px)。">
      <Card>
        <div className="flex flex-wrap gap-6">
          {RADIUS_TOKENS.map((t) => (
            <div key={t.name} className="flex flex-col items-center gap-2">
              <div
                className={cn("w-16 h-16 bg-bg-overlay border border-border-default", t.class)}
              />
              <div className="text-center">
                <div className="text-xs num text-text-primary">{t.name}</div>
                <div className="text-xs num text-text-tertiary">{t.px}</div>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </Section>
  );
}

function ElevationScale() {
  return (
    <Section title="Elevation Scale" subtitle="Linear-style：用層級背景色表達深淺，不用 shadow。">
      <Card>
        <div className="space-y-3">
          <div className="bg-bg-base border border-border-subtle rounded-md px-4 py-3 flex items-center justify-between">
            <span className="text-sm">Elevation 0 — page background</span>
            <span className="text-xs num text-text-tertiary">--bg-base #0A0E1A</span>
          </div>
          <div className="bg-bg-elevated border border-border-subtle rounded-md px-4 py-3 flex items-center justify-between">
            <span className="text-sm">Elevation 1 — card / panel</span>
            <span className="text-xs num text-text-tertiary">--bg-elevated #111827</span>
          </div>
          <div className="bg-bg-overlay border border-border-default rounded-md px-4 py-3 flex items-center justify-between">
            <span className="text-sm">Elevation 2 — hover / popover</span>
            <span className="text-xs num text-text-tertiary">--bg-overlay #1F2937</span>
          </div>
        </div>
      </Card>
    </Section>
  );
}

// ---------------------------------------------------------------------------
// Typography（T3.1.1 加 spec block）
// ---------------------------------------------------------------------------
const TYPE_SPECS: {
  sample: string;
  className: string;
  spec: string;
}[] = [
  {
    sample: "Display 32px",
    className: "text-3xl font-semibold tracking-tight",
    spec: "font-size: 32px / line-height: 40px / letter-spacing: -0.02em / weight: 600",
  },
  {
    sample: "Heading 24px",
    className: "text-2xl font-semibold",
    spec: "font-size: 24px / line-height: 32px / letter-spacing: -0.01em / weight: 600",
  },
  {
    sample: "Subheading 18px",
    className: "text-lg font-semibold",
    spec: "font-size: 18px / line-height: 28px / weight: 600",
  },
  {
    sample: "Body 15px",
    className: "text-[15px] font-normal",
    spec: "font-size: 15px / line-height: 24px / weight: 400",
  },
  {
    sample: "Label 13px",
    className: "text-[13px] font-medium text-text-secondary",
    spec: "font-size: 13px / line-height: 20px / weight: 500",
  },
  {
    sample: "Caption 11px",
    className: "text-[11px] uppercase tracking-wider text-text-tertiary",
    spec: "font-size: 11px / line-height: 16px / letter-spacing: 0.05em / weight: 400",
  },
];

function TypographySpec() {
  return (
    <Section title="Typography" subtitle="Inter 為 body；數字一律 .num（JetBrains Mono）。">
      <Card>
        <div className="space-y-6">
          {TYPE_SPECS.map((t) => (
            <div key={t.sample} className="space-y-1.5">
              <p className={t.className}>{t.sample}</p>
              <code className="text-xs text-text-tertiary num block">{t.spec}</code>
            </div>
          ))}
          <div className="pt-4 border-t border-border-subtle space-y-1.5">
            <div className="num text-2xl text-accent-primary">
              DO 5.83 mg/L · pH 8.04 · Temp 28.2°C
            </div>
            <code className="text-xs text-text-tertiary num block">
              Numeric: JetBrains Mono / tabular-nums / use .num class
            </code>
          </div>
        </div>
      </Card>
    </Section>
  );
}

// ---------------------------------------------------------------------------
// Pond cards mockup（T3.1.1 改 indicator bar）
// ---------------------------------------------------------------------------
function PondCardsMockup() {
  return (
    <Section
      title="Pond Cards Mockup"
      subtitle="T3.3 Dashboard 將如此呈現：normal / warning / critical 三狀態。"
    >
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <PondCardMockup
          name="A 池"
          species="白蝦 · 60 天"
          doMgL={5.83}
          ph={8.04}
          temp={28.2}
          status="normal"
          trend="↑ rising"
          sparklineData={SPARK_NORMAL}
        />
        <PondCardMockup
          name="B 池"
          species="吳郭魚 · 30 天"
          doMgL={3.91}
          ph={7.82}
          temp={28.6}
          status="warning"
          trend="↓ falling"
          alertText="do_warning · 持續 12 分鐘"
          sparklineData={SPARK_WARNING}
        />
        <PondCardMockup
          name="C 池"
          species="金目鱸 · 5 天"
          doMgL={2.74}
          ph={7.95}
          temp={27.9}
          status="critical"
          trend="↓ falling"
          alertText="do_critical"
          sparklineData={SPARK_CRITICAL}
        />
      </div>
    </Section>
  );
}

interface PondCardMockupProps {
  name: string;
  species: string;
  doMgL: number;
  ph: number;
  temp: number;
  status: "normal" | "warning" | "critical";
  trend: string;
  alertText?: string;
  /** 8 點 DO 趨勢資料；三狀態 PondCard 一律顯示 sparkline（設計規則）。 */
  sparklineData: number[];
}

function PondCardMockup(props: PondCardMockupProps) {
  return (
    <Card className="relative">
      {/* T3.1.1-A 收斂：移除整張 Card 的 pulse；警示由 dot pulse + bar + 紅數字三層表達 */}
      {/* T3.1.1 強化 3：左側 2px 垂直 indicator bar 取代右上 badge */}
      {props.status !== "normal" && (
        <div
          className={cn(
            "absolute left-0 top-0 bottom-0 w-[2px] rounded-l-lg",
            props.status === "critical" && "bg-status-critical",
            props.status === "warning" && "bg-status-warning",
          )}
        />
      )}

      {/* Header — 標題乾淨，無右上 badge */}
      <div className="flex items-center gap-2 mb-1">
        <StatusDot level={props.status} pulse={props.status === "critical"} />
        <h3 className="font-semibold text-base">{props.name}</h3>
      </div>
      <div className="text-xs text-text-tertiary mb-4">{props.species}</div>

      {/* DO 主數值 + 趨勢 + sparkline（critical only） */}
      <div className="mb-4">
        <div className="text-xs text-text-tertiary mb-1">DO (mg/L)</div>
        <div className="flex items-baseline gap-2">
          <span
            className={cn(
              "text-3xl num font-semibold",
              props.status === "critical" && "text-status-critical",
              props.status === "warning" && "text-status-warning",
              props.status === "normal" && "text-text-primary",
            )}
          >
            {props.doMgL.toFixed(2)}
          </span>
          <span
            className={cn(
              "text-xs num",
              props.status === "normal" && "text-status-normal",
              props.status === "warning" && "text-status-warning",
              props.status === "critical" && "text-status-critical",
            )}
          >
            {props.trend}
          </span>
        </div>
        <div className="mt-2">
          <DropSparkline data={props.sparklineData} level={props.status} />
        </div>
      </div>

      {/* pH / Temp metrics */}
      <div className="grid grid-cols-2 gap-3 text-xs mb-3">
        <div>
          <div className="text-text-tertiary mb-0.5">pH</div>
          <div className="num text-text-primary">{props.ph.toFixed(2)}</div>
        </div>
        <div>
          <div className="text-text-tertiary mb-0.5">Temp (°C)</div>
          <div className="num text-text-primary">{props.temp.toFixed(1)}</div>
        </div>
      </div>

      {/* T3.1.1 強化 3：警報類別字串移到底部 metadata */}
      {props.alertText && (
        <div className="pt-3 border-t border-border-subtle">
          <code
            className={cn(
              "text-[11px] num",
              props.status === "critical" && "text-status-critical",
              props.status === "warning" && "text-status-warning",
            )}
          >
            {props.alertText}
          </code>
        </div>
      )}
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Sparkline Patterns（T3.1.1-A2：token 2nd usage point + design rule visualization）
// ---------------------------------------------------------------------------
function SparklinePatterns() {
  return (
    <Section
      title="Sparkline Patterns"
      subtitle="DropSparkline 三狀態同步展示。stroke + glow 配對：每組各兩處使用點（PondCard 內 + 此 showcase），滿足 MODULE.md「Token 必有兩處使用」健康度規則。"
    >
      <Card>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <SparkPatternRow
            level="normal"
            label="normal"
            stroke="--accent-primary"
            glow="--accent-glow"
            data={SPARK_NORMAL}
          />
          <SparkPatternRow
            level="warning"
            label="warning"
            stroke="--status-warning"
            glow="--status-warning-glow"
            data={SPARK_WARNING}
          />
          <SparkPatternRow
            level="critical"
            label="critical"
            stroke="--status-critical"
            glow="--status-critical-glow"
            data={SPARK_CRITICAL}
          />
        </div>
      </Card>
    </Section>
  );
}

interface SparkPatternRowProps {
  level: "normal" | "warning" | "critical";
  label: string;
  stroke: string;
  glow: string;
  data: number[];
}

function SparkPatternRow(props: SparkPatternRowProps) {
  return (
    <div className="flex flex-col gap-2 px-4 py-3 bg-bg-base border border-border-subtle rounded-md">
      <div className="text-xs uppercase tracking-wider text-text-tertiary">{props.label}</div>
      <DropSparkline data={props.data} level={props.level} width={120} height={28} />
      <div className="text-[11px] num text-text-tertiary leading-relaxed">
        <div>stroke {props.stroke}</div>
        <div>glow&nbsp;&nbsp; {props.glow}</div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Chart Preview（T3.1.1 強化 7：T3.4 MetricChart 視覺契約）
// ---------------------------------------------------------------------------
function ChartPreview() {
  // 24 個資料點（每小時一筆 0:00-23:00），DO 從 7.6 mg/L 經午後高峰再下跌到 5.83
  // viewBox: 0,0,600,220（多 20px 容納 X 軸時間刻度）
  // padding：左 40（Y label）右 60（last point label）上 16 下 44（X label + tick gap）
  // Y 軸範圍 0-12 mg/L，4 條 grid lines（0/4/8/12）
  // X 軸 5 個刻度：00 / 06 / 12 / 18 / 24（凌晨 02-06 區段顏色微突出，§1 痛點 #1 重點時段）
  const data = [
    7.6, 7.4, 7.2, 7.0, 6.9, 6.8, 6.9, 7.1, 7.4, 7.8, 8.1, 8.3, 8.4, 8.3, 8.0, 7.5, 6.9, 6.4, 6.0,
    5.9, 5.8, 5.7, 5.78, 5.83,
  ];
  const xLeft = 40;
  const xRight = 540;
  const yTop = 16;
  const yBottom = 176; // 圖表底部（X 軸刻度在底下）
  const yMax = 12;
  const xStep = (xRight - xLeft) / (data.length - 1);
  const yPx = (v: number) => yBottom - (v / yMax) * (yBottom - yTop);
  const xPx = (i: number) => xLeft + i * xStep;
  const path = data
    .map((v, i) => `${i === 0 ? "M" : "L"}${xPx(i).toFixed(1)},${yPx(v).toFixed(1)}`)
    .join(" ");
  const lastX = xPx(data.length - 1);
  const lastY = yPx(data[data.length - 1] ?? 0);
  // critical zone band：DO < 4.0
  const criticalY = yPx(4);

  const yGridValues = [0, 4, 8, 12];
  // X 軸刻度：每 6 小時，hour 索引 0/6/12/18/23（最後是 23 不是 24，data 是 24 點）
  const xTicks = [0, 6, 12, 18, 23] as const;
  // 凌晨 02-06 是養殖場最危險時段（架構書 §1 痛點 #1：凌晨缺氧暴斃）
  // 在 X 軸刻度上微突出 06 那筆（顏色用 status-warning，提示「這時段最危險」）
  const dawnHighlightHour = 6;

  return (
    <Section
      title="Chart Preview"
      subtitle="DO 24h trend (last 24 hours) — T3.4 MetricChart（Recharts）將還原此視覺：grid 4 線、critical zone 淺紅、青綠 DO 線、last point label、X 軸時間刻度（凌晨 02-06 為 §1 痛點重點時段）。"
    >
      <Card>
        <svg
          width="100%"
          viewBox="0 0 600 220"
          role="img"
          aria-label="DO 24h trend chart preview"
          className="overflow-visible"
        >
          {/* Critical zone band：DO < 4.0 */}
          <rect
            x={xLeft}
            y={criticalY}
            width={xRight - xLeft}
            height={yBottom - criticalY}
            fill="rgba(239, 68, 68, 0.06)"
          />
          {/* Horizontal grid lines */}
          {yGridValues.map((v) => (
            <g key={v}>
              <line
                x1={xLeft}
                x2={xRight}
                y1={yPx(v)}
                y2={yPx(v)}
                stroke="var(--chart-grid)"
                strokeWidth="1"
              />
              <text
                x={xLeft - 8}
                y={yPx(v) + 4}
                fontSize="11"
                fill="var(--text-tertiary)"
                textAnchor="end"
                fontFamily="JetBrains Mono, monospace"
              >
                {v}
              </text>
            </g>
          ))}
          {/* Y axis label */}
          <text
            x={xLeft - 8}
            y={yTop - 4}
            fontSize="10"
            fill="var(--text-tertiary)"
            textAnchor="end"
            fontFamily="JetBrains Mono, monospace"
          >
            mg/L
          </text>
          {/* Data line */}
          <path d={path} stroke="var(--chart-do)" strokeWidth="2" fill="none" />
          {/* Last point */}
          <circle cx={lastX} cy={lastY} r="3.5" fill="var(--chart-do)" />
          <line
            x1={lastX}
            x2={lastX + 12}
            y1={lastY}
            y2={lastY}
            stroke="var(--chart-do)"
            strokeWidth="1"
          />
          <text
            x={lastX + 16}
            y={lastY + 4}
            fontSize="12"
            fill="var(--chart-do)"
            fontFamily="JetBrains Mono, monospace"
          >
            DO 5.83
          </text>
          {/* X 軸時間刻度：每 6 小時 + 凌晨 02-06 警示色（架構書 §1 痛點 #1 重點時段） */}
          {xTicks.map((h, i) => {
            const labelHour = i === xTicks.length - 1 ? 24 : h;
            const isDawn = h === dawnHighlightHour;
            const dataIndex = i === xTicks.length - 1 ? data.length - 1 : h;
            return (
              <g key={h}>
                <line
                  x1={xPx(dataIndex)}
                  x2={xPx(dataIndex)}
                  y1={yBottom}
                  y2={yBottom + 4}
                  stroke="var(--chart-grid)"
                  strokeWidth="1"
                />
                <text
                  x={xPx(dataIndex)}
                  y={yBottom + 18}
                  fontSize="10"
                  fill={isDawn ? "var(--status-warning)" : "var(--text-tertiary)"}
                  textAnchor="middle"
                  fontFamily="JetBrains Mono, monospace"
                >
                  {labelHour.toString().padStart(2, "0")}
                </text>
              </g>
            );
          })}
          <text
            x={xRight + 8}
            y={yBottom + 18}
            fontSize="10"
            fill="var(--text-tertiary)"
            textAnchor="start"
            fontFamily="JetBrains Mono, monospace"
          >
            hour
          </text>
        </svg>
        <div className="mt-3 flex items-center gap-4 text-[11px] num text-text-tertiary">
          <span className="flex items-center gap-1.5">
            <span className="inline-block w-3 h-0.5 bg-chart-do" />
            DO (mg/L)
          </span>
          <span className="flex items-center gap-1.5">
            <span
              className="inline-block w-3 h-3 rounded-sm"
              style={{ backgroundColor: "rgba(239, 68, 68, 0.06)" }}
            />
            critical zone (DO &lt; 4.0)
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block w-2 h-2 rounded-full bg-status-warning" />
            dawn 02-06 (§1 痛點 #1 重點時段)
          </span>
          <span className="ml-auto">// TODO(T3.4): replace with Recharts impl</span>
        </div>
      </Card>
    </Section>
  );
}

// ---------------------------------------------------------------------------
function ButtonShowcase() {
  return (
    <Section title="Buttons">
      <Card>
        <div className="flex flex-wrap gap-3">
          <Button variant="primary">Primary action</Button>
          <Button variant="primary" disabled>
            Primary disabled
          </Button>
          <Button variant="ghost">Ghost action</Button>
          <Button variant="ghost" disabled>
            Ghost disabled
          </Button>
        </div>
      </Card>
    </Section>
  );
}

// ---------------------------------------------------------------------------
function Footer() {
  return (
    <footer className="mt-16 pt-8 border-t border-border-subtle text-text-tertiary text-xs num space-y-1">
      <div>Tailwind: v3.4.x | React: 19.x | Vite: 8.x | Build: T3.1.1 design system showcase</div>
      <div>// TODO(T3.3): 取代為 Dashboard route</div>
      <div>// TODO(T3.4): Chart Preview 換成 Recharts MetricChart</div>
    </footer>
  );
}

export default App;
