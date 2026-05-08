import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { ChartPreviewSvg } from "@/components/charts/ChartPreviewSvg";
import { Header } from "@/components/layout/Header";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DropSparkline } from "@/components/ui/DropSparkline";
import { LoadingCard } from "@/components/ui/LoadingCard";
import { ErrorCard } from "@/components/ui/ErrorCard";
import { StatusDot } from "@/components/ui/StatusDot";
import { cn } from "@/lib/cn";

// ---------------------------------------------------------------------------
// PondCard sparkline 種子資料（3 狀態各一組 8 點）
// ---------------------------------------------------------------------------
const SPARK_NORMAL = [5.5, 5.6, 5.7, 5.6, 5.8, 5.7, 5.85, 5.83];
const SPARK_WARNING = [5.2, 5.0, 4.8, 4.5, 4.3, 4.1, 4.0, 3.91];
const SPARK_CRITICAL = [5.4, 5.0, 4.6, 4.0, 3.5, 3.1, 2.9, 2.74];

const SHOWCASE_PONDS = [
  { id: 1, name: "A 池" },
  { id: 2, name: "B 池" },
  { id: 3, name: "C 池" },
];

/**
 * Design System Reference 頁（/showcase）。
 *
 * T3.3 從原 App.tsx 抽離。Hero 區塊保留作為 mockup reference，spec sections
 * 在下方提供 token / 元件 / 排版 / 動效 等視覺契約。
 *
 * 真實 Dashboard 在 /dashboard（pages/Dashboard.tsx）。
 */
export function DesignSystemShowcase() {
  return (
    <div className="min-h-screen">
      <Header
        ponds={SHOWCASE_PONDS}
        activePondId={1}
        openAlertsCount={2}
        onSelectPond={() => {
          /* showcase: 不接 callback */
        }}
      />
      <DashboardHero />
      <SpecDivider />
      <div className="max-w-[1440px] mx-auto px-8 lg:px-12 py-12 lg:py-16">
        <SpecHeader />
        <ColorSwatches />
        <SpacingScale />
        <RadiusScale />
        <ElevationScale />
        <TypographySpec />
        <PondCardsMockup />
        <SparklinePatterns />
        <ChartPreview />
        <ButtonShowcase />
        <SkeletonShowcase />
        <DesignDecisions />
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

function SpecHeader() {
  return (
    <header className="mb-16">
      <h1 className="text-3xl font-semibold tracking-tight mb-2">AquaWatch — Design System</h1>
      <p className="text-text-secondary text-sm">
        T3.3. Component reference. Real dashboard at{" "}
        <Link to="/dashboard" className="text-accent-primary hover:underline">
          /dashboard
        </Link>
        .
      </p>
    </header>
  );
}

// ---------------------------------------------------------------------------
// Dashboard Hero（T3.1.2 mockup）
// ---------------------------------------------------------------------------
function DashboardHero() {
  return (
    <div className="max-w-[1440px] mx-auto px-8 lg:px-12 py-8 space-y-6">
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
      <Card>
        <h3 className="text-sm font-mono text-text-secondary mb-4">DO 24h trend — A 池 (mockup)</h3>
        <ChartPreviewSvg width="100%" showLegend={false} showCriticalZone />
      </Card>
    </div>
  );
}

function SpecDivider() {
  return (
    <div className="max-w-[1440px] mx-auto px-8 lg:px-12 mt-8">
      <div className="border-t border-border-subtle pt-6 text-center">
        <h2 className="text-xs uppercase tracking-wider text-text-tertiary num">
          ↓ Design System Reference ↓
        </h2>
      </div>
    </div>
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
// Spacing / Radius / Elevation scales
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
    <Section
      title="Spacing Scale"
      subtitle="4px base，遞增展示。T3.3 起 Tailwind class（p-/gap-/m-）真實 read var(--space-*)。"
    >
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
    <Section title="Radius Scale" subtitle="預設 Card 用 lg (8px)；xl (12px) 用於 LoadingCard skeleton。">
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
// Typography
// ---------------------------------------------------------------------------
const TYPE_SPECS: { sample: string; className: string; spec: string }[] = [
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
// Pond cards mockup (reference)
// ---------------------------------------------------------------------------
function PondCardsMockup() {
  return (
    <Section
      title="Pond Cards Mockup"
      subtitle="reference：normal / warning / critical 三狀態。真實版見 src/components/ui/PondCard.tsx。"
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
  sparklineData: number[];
}

function PondCardMockup(props: PondCardMockupProps) {
  return (
    <Card className="relative">
      {props.status !== "normal" && (
        <div
          className={cn(
            "absolute left-0 top-0 bottom-0 w-[2px] rounded-l-lg",
            props.status === "critical" && "bg-status-critical",
            props.status === "warning" && "bg-status-warning",
          )}
        />
      )}
      <div className="flex items-center gap-2 mb-1">
        <StatusDot level={props.status} pulse={props.status === "critical"} />
        <h3 className="font-semibold text-base">{props.name}</h3>
      </div>
      <div className="text-xs text-text-tertiary mb-4">{props.species}</div>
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
// Sparkline Patterns
// ---------------------------------------------------------------------------
function SparklinePatterns() {
  return (
    <Section
      title="Sparkline Patterns"
      subtitle="DropSparkline 三狀態同步展示；token 必有兩處使用規則的可視化（PondCard + showcase）。"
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
// Chart Preview reference
// ---------------------------------------------------------------------------
function ChartPreview() {
  return (
    <Section
      title="Chart Preview"
      subtitle="DO 24h trend reference — T3.4 MetricChart（Recharts）將還原此視覺。"
    >
      <Card>
        <ChartPreviewSvg width={600} showLegend showCriticalZone />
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
function SkeletonShowcase() {
  return (
    <Section
      title="Loading & Error States"
      subtitle="LoadingCard 用 Tailwind animate-pulse（中性灰呼吸感，與 alert pulse 不同語意）；ErrorCard 顯示 user-friendly 訊息 + 重試。"
    >
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <LoadingCard rows={4} />
        <ErrorCard
          message="網路連線異常，請檢查後端服務或網路狀態"
          onRetry={() => {
            /* showcase: noop */
          }}
        />
      </div>
    </Section>
  );
}

// ---------------------------------------------------------------------------
function DesignDecisions() {
  return (
    <Section title="Design Decisions">
      <Card>
        <div className="font-mono text-text-tertiary text-xs space-y-1 leading-relaxed">
          <div>
            <span className="text-text-secondary">// Why dark theme?</span>{" "}
            工業監控介面標準（Grafana/Datadog/Tesla），警報色在深底對比最強
          </div>
          <div>
            <span className="text-text-secondary">// Why indicator bar?</span>{" "}
            左側 2px bar 不搶 header 視線，與 dot/字色形成三層警示語意
          </div>
          <div>
            <span className="text-text-secondary">// Why elevation bg?</span>{" "}
            用 bg 層次表達深度比 shadow 更乾淨，避免 dashboard 卡片浮起的新手感
          </div>
          <div>
            <span className="text-text-secondary">// Why URL is source of truth?</span>{" "}
            分享連結 + 重整保留 + Back 按鈕語意正確；store 訂閱 URL 而非雙寫
          </div>
        </div>
      </Card>
    </Section>
  );
}

// ---------------------------------------------------------------------------
function Footer() {
  return (
    <footer className="mt-16 pt-8 border-t border-border-subtle text-text-tertiary text-xs num space-y-1">
      <div>Tailwind: v3.4.x | React: 19.x | Vite: 8.x | Build: T3.3 dashboard live data</div>
      <div>
        <Link to="/dashboard" className="text-accent-primary hover:underline">
          → Real Dashboard
        </Link>
      </div>
      <div>// TODO(T3.4): Chart Preview 換成 Recharts MetricChart</div>
    </footer>
  );
}
