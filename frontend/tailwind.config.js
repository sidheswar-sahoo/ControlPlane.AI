/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        cp: {
          bg: "#0b0f14",
          panel: "#121821",
          panel2: "#171f2a",
          border: "#232c39",
          accent: "#3ddc97",
          accent2: "#5b8def",
          warn: "#f5a623",
          danger: "#f2545b",
          text: "#e6edf3",
          muted: "#8b98a9",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
    },
  },
  plugins: [],
};
