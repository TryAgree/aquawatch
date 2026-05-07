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
        // 警報「警示型」光暈擴散（T3.1.1 修正：移除粉紅甜味，改成乾淨紅環擴散）
        "alert-pulse": {
          "0%, 100%": {
            boxShadow:
              "0 0 0 1px var(--status-critical), 0 0 0 0 rgba(239, 68, 68, 0.4)",
          },
          "50%": {
            boxShadow:
              "0 0 0 1px var(--status-critical), 0 0 0 6px rgba(239, 68, 68, 0)",
          },
        },
      },
      animation: {
        "alert-pulse": "alert-pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite",
      },
    },
  },
  plugins: [],
};
