/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#F1EEE4",      // muted parchment, cooler than the generic warm-cream default
        ink: "#1C2B39",        // deep ink navy - primary text + accent (replaces terracotta)
        inkfaint: "#48576A",
        rule: "#C9C2AE",       // ruled-notebook line color
        brick: "#9C4A3F",      // "study immediately" - muted brick, not vivid terracotta
        amber: "#B8862E",      // "study next"
        moss: "#43614A",       // "revise later" / mastered
      },
      fontFamily: {
        display: ["var(--font-fraunces)", "serif"],
        body: ["var(--font-plex-sans)", "sans-serif"],
        mono: ["var(--font-plex-mono)", "monospace"],
      },
      backgroundImage: {
        "ruled-paper":
          "repeating-linear-gradient(to bottom, transparent, transparent 27px, #C9C2AE33 28px)",
      },
    },
  },
  plugins: [],
};
