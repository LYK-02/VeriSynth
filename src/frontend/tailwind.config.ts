import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        paper: "var(--paper)",
        surface: "var(--surface)",
        ink: "var(--ink)",
        muted: "var(--muted)",
        rule: "var(--rule)",
        accent: "var(--accent)",
        highlight: "var(--highlight)",
        verified: "var(--verified)",
        weak: "var(--weak)",
        rejected: "var(--rejected)",
        "accent-tint": "var(--accent-tint)",
        "verified-tint": "var(--verified-tint)",
        "weak-tint": "var(--weak-tint)",
        "rejected-tint": "var(--rejected-tint)",
      },
      fontFamily: {
        serif: ["var(--font-serif)", "Georgia", "serif"],
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
      borderRadius: {
        card: "var(--radius-card)",
        button: "var(--radius-button)",
      },
      boxShadow: {
        subtle: "var(--shadow-subtle)",
      },
      maxWidth: {
        content: "var(--max-content-width)",
      },
      transitionDuration: {
        fast: "var(--motion-fast)",
      },
    },
  },
  plugins: [],
};

export default config;
