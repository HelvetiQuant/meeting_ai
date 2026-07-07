/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: {
          DEFAULT: "#0b0f1a",
          soft: "#111726",
          card: "#161e30",
          hover: "#1c2740",
        },
        brand: {
          DEFAULT: "#6366f1",
          light: "#818cf8",
          glow: "#a5b4fc",
        },
        accent: "#22d3ee",
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "system-ui", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 40px -10px rgba(99,102,241,0.6)",
        card: "0 8px 30px -12px rgba(0,0,0,0.5)",
      },
      keyframes: {
        shimmer: {
          "100%": { transform: "translateX(100%)" },
        },
      },
      animation: {
        shimmer: "shimmer 1.5s infinite",
      },
    },
  },
  plugins: [],
};
