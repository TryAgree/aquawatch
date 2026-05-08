/** @type {import('tailwindcss').Config} */
// 所有 design tokens 走 var(--xxx) 讀 tokens.css，改色 / 改間距只動 tokens.css 一個地方。
// tokens.css 是 single source of truth；本檔僅是 Tailwind class 的「索引」。
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        bg: {
          base: "var(--bg-base)",
          elevated: "var(--bg-elevated)",
          overlay: "var(--bg-overlay)",
        },
        border: {
          subtle: "var(--border-subtle)",
          default: "var(--border-default)",
        },
        text: {
          primary: "var(--text-primary)",
          secondary: "var(--text-secondary)",
          tertiary: "var(--text-tertiary)",
        },
        accent: {
          primary: "var(--accent-primary)",
          glow: "var(--accent-glow)",
        },
        status: {
          normal: "var(--status-normal)",
          warning: "var(--status-warning)",
          "warning-glow": "var(--status-warning-glow)",
          critical: "var(--status-critical)",
          "critical-glow": "var(--status-critical-glow)",
        },
        chart: {
          do: "var(--chart-do)",
          ph: "var(--chart-ph)",
          temp: "var(--chart-temp)",
          grid: "var(--chart-grid)",
        },
      },
      fontFamily: {
        sans: ['"Inter"', "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      // T3.3 audit gate (ADR-0004)：spacing scale 走 var(--space-*) 讓既有 p-/gap-/m-/mt-
      // 等 class 真實 read token，不再只是 SpacingScale showcase 中的 spec。
      // 視覺零變化（4px base 與既有 Tailwind 預設一致），但 token 取得真實使用點。
      // 只 extend 我們有定義的 1/2/3/4/6/8/12/16；其他 scale (5/7/9/10/14/...) 保留預設。
      spacing: {
        1: "var(--space-1)",
        2: "var(--space-2)",
        3: "var(--space-3)",
        4: "var(--space-4)",
        6: "var(--space-6)",
        8: "var(--space-8)",
        12: "var(--space-12)",
        16: "var(--space-16)",
      },
      borderRadius: {
        // Tailwind 預設 sm/md/lg/xl/full 名稱直接映射到 tokens（保留語意）
        sm: "var(--radius-sm)",
        md: "var(--radius-md)",
        lg: "var(--radius-lg)",
        xl: "var(--radius-xl)",
        full: "var(--radius-full)",
      },
      transitionDuration: {
        DEFAULT: "200ms",
      },
      transitionTimingFunction: {
        DEFAULT: "cubic-bezier(0, 0, 0.2, 1)", // ease-out
      },
      keyframes: {
        // T3.1.1-A 收斂：pulse 從整張 Card 移到 StatusDot（小範圍動效避免訊號疲勞）。
        // 警示三層次：indicator bar 顏色（狀態存在）+ Dot pulse（即時警示）+ 紅色數字（具體問題）。
        // 0%/100% 用 --status-critical（實心紅環貼合 dot），50% 用 transparent
        // 讓環淡出。原本 hardcode rgba(239,68,68,0) 換成 transparent 移除 hex 依賴。
        "status-pulse": {
          "0%, 100%": { boxShadow: "0 0 0 0 var(--status-critical)" },
          "50%": { boxShadow: "0 0 0 4px transparent" },
        },
      },
      animation: {
        "status-pulse": "status-pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite",
      },
    },
  },
  plugins: [],
};
