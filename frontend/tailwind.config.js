/** @type {import('tailwindcss').Config} */
// 顏色全部走 var(--xxx) 讀 tokens.css，改色只動 tokens.css 一個地方。
// tokens.css 是 single source of truth；本檔僅是 Tailwind class 對應的「索引」。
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
        // Card 圓角 8px = rounded-lg；保留預設名稱
      },
      transitionDuration: {
        DEFAULT: "200ms",
      },
      transitionTimingFunction: {
        DEFAULT: "cubic-bezier(0, 0, 0.2, 1)", // ease-out
      },
      keyframes: {
        // 警報「光暈擴散」動畫（取代 Tailwind 內建 animate-pulse 的淡入淡出）
        "alert-pulse": {
          "0%, 100%": { boxShadow: "0 0 0 0 var(--status-critical-glow)" },
          "50%": { boxShadow: "0 0 0 8px transparent" },
        },
      },
      animation: {
        "alert-pulse": "alert-pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite",
      },
    },
  },
  plugins: [],
};
