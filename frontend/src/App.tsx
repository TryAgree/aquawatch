import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusDot } from "@/components/ui/StatusDot";

/**
 * T3.1 設計系統 showcase。
 *
 * 把所有 token + 自刻元件展示一次，方便阿恩 review 視覺方向是否符合
 * 「Linear × 海洋監控」設計定錨。三張 Card 對應 T3.3 真實 Dashboard
 * 樣貌（normal / warning / critical），確認後直接放行 T3.3 照做。
 *
 * TODO(T3.3): 取代為 Dashboard route。
 */
function App() {
  return (
    <div className="min-h-screen px-8 py-12 max-w-6xl mx-auto">
      <Header />
      <ColorSwatches />
      <PondCardsMockup />
      <ButtonShowcase />
      <TypographySample />
      <Footer />
    </div>
  );
}

// ---------------------------------------------------------------------------
function Header() {
  return (
    <header className="mb-12">
      <h1 className="text-3xl font-semibold tracking-tight mb-2">AquaWatch — Design System</h1>
      <p className="text-text-secondary text-sm">
        T3.1 setup. Verify visual direction (Linear × 海洋監控) before T3.2 開工。
      </p>
    </header>
  );
}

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
      ["--status-critical", "#EF4444"],
      ["--status-critical-glow", "#FCA5A5"],
    ],
  },
];

function ColorSwatches() {
  return (
    <section className="mb-16">
      <h2 className="text-lg font-semibold mb-4">Color Tokens</h2>
      <div className="space-y-6">
        {SWATCHES.map((g) => (
          <div key={g.group}>
            <div className="text-xs uppercase tracking-wider text-text-tertiary mb-2">
              {g.group}
            </div>
            <div className="flex flex-wrap gap-3">
              {g.tokens.map(([varName, hex]) => (
                <div
                  key={varName}
                  className="flex items-center gap-3 px-3 py-2 bg-bg-elevated border border-border-subtle rounded-md"
                >
                  <span
                    className="inline-block w-6 h-6 rounded border border-border-subtle"
                    style={{ backgroundColor: `var(${varName})` }}
                  />
                  <div className="flex flex-col">
                    <span className="text-xs num text-text-primary">{varName}</span>
                    <span className="text-xs num text-text-tertiary">{hex}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}

// ---------------------------------------------------------------------------
function PondCardsMockup() {
  return (
    <section className="mb-16">
      <h2 className="text-lg font-semibold mb-1">Pond Cards Mockup</h2>
      <p className="text-text-tertiary text-sm mb-4">
        T3.3 Dashboard 將如此呈現：normal / warning / critical 三種狀態。
      </p>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <PondCardMockup
          name="A 池"
          species="白蝦 · 60 天"
          do={5.83}
          ph={8.04}
          temp={28.2}
          status="normal"
          trend="↑ rising"
        />
        <PondCardMockup
          name="B 池"
          species="吳郭魚 · 30 天"
          do={3.91}
          ph={7.82}
          temp={28.6}
          status="warning"
          trend="↓ falling"
          warningText="do_warning · 持續 12 分鐘"
        />
        <PondCardMockup
          name="C 池"
          species="金目鱸 · 5 天"
          do={2.74}
          ph={7.95}
          temp={27.9}
          status="critical"
          trend="↓ falling"
          criticalBadge="do_critical"
        />
      </div>
    </section>
  );
}

interface PondCardMockupProps {
  name: string;
  species: string;
  do: number;
  ph: number;
  temp: number;
  status: "normal" | "warning" | "critical";
  trend: string;
  warningText?: string;
  criticalBadge?: string;
}

function PondCardMockup(props: PondCardMockupProps) {
  return (
    <Card className={props.status === "critical" ? "animate-alert-pulse" : ""}>
      <div className="flex items-start justify-between mb-3">
        <div>
          <div className="flex items-center gap-2">
            <StatusDot level={props.status} pulse={props.status === "critical"} />
            <h3 className="font-semibold text-base">{props.name}</h3>
          </div>
          <div className="text-xs text-text-tertiary mt-0.5">{props.species}</div>
        </div>
        {props.criticalBadge && (
          <span className="text-xs num px-2 py-1 rounded bg-status-critical/15 text-status-critical border border-status-critical/30">
            {props.criticalBadge}
          </span>
        )}
      </div>

      <div className="mb-3">
        <div className="text-xs text-text-tertiary mb-1">DO (mg/L)</div>
        <div className="flex items-baseline gap-2">
          <span className="text-3xl num font-semibold text-text-primary">
            {props.do.toFixed(2)}
          </span>
          <span
            className={
              props.status === "normal"
                ? "text-xs num text-status-normal"
                : "text-xs num text-status-warning"
            }
          >
            {props.trend}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 text-xs">
        <div>
          <div className="text-text-tertiary mb-0.5">pH</div>
          <div className="num text-text-primary">{props.ph.toFixed(2)}</div>
        </div>
        <div>
          <div className="text-text-tertiary mb-0.5">Temp (°C)</div>
          <div className="num text-text-primary">{props.temp.toFixed(1)}</div>
        </div>
      </div>

      {props.warningText && (
        <div className="mt-3 pt-3 border-t border-border-subtle text-xs num text-status-warning">
          ⚠ {props.warningText}
        </div>
      )}
    </Card>
  );
}

// ---------------------------------------------------------------------------
function ButtonShowcase() {
  return (
    <section className="mb-16">
      <h2 className="text-lg font-semibold mb-4">Buttons</h2>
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
    </section>
  );
}

// ---------------------------------------------------------------------------
function TypographySample() {
  return (
    <section className="mb-16">
      <h2 className="text-lg font-semibold mb-4">Typography</h2>
      <Card>
        <div className="text-2xl font-bold mb-1">Inter 700 — heading bold</div>
        <div className="text-lg font-semibold mb-1">Inter 600 — heading semibold</div>
        <div className="text-base font-medium mb-1">Inter 500 — medium</div>
        <div className="text-sm text-text-secondary mb-4">
          Inter 400 — body text，為小型家庭式養殖戶設計的水質監控、病害早期預警與日誌報表系統。
        </div>
        <div className="text-text-tertiary text-xs uppercase tracking-wider mb-2">
          Numeric (JetBrains Mono)
        </div>
        <div className="num text-2xl text-accent-primary">DO 5.83 mg/L · pH 8.04 · Temp 28.2°C</div>
        <div className="num text-sm text-text-tertiary mt-1">measured_at 2026-05-07T13:25:00Z</div>
      </Card>
    </section>
  );
}

// ---------------------------------------------------------------------------
function Footer() {
  return (
    <footer className="mt-16 pt-8 border-t border-border-subtle text-text-tertiary text-xs num">
      <div>Tailwind: v3.4.x | React: 19.x | Vite: 8.x | Build: T3.1 design system showcase</div>
      <div>// TODO(T3.3): 取代為 Dashboard route</div>
    </footer>
  );
}

export default App;
