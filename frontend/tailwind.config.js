/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        geist: ['"Geist"', "system-ui", "sans-serif"],
        sans: ['"Geist"', "system-ui", "sans-serif"],
        "serif-display": ['"Instrument Serif"', '"Noto Serif SC"', "serif"],
        apple: [
          "-apple-system",
          "BlinkMacSystemFont",
          '"SF Pro Text"',
          '"SF Pro Display"',
          '"Segoe UI"',
          "Roboto",
          '"Helvetica Neue"',
          "Arial",
          "sans-serif",
        ],
        arabic: ['"Noto Naskh Arabic"', "serif"],
      },
      colors: {
        accent: "#e02020",
        ink: {
          950: "#0c0b0b",
          900: "#141312",
          800: "#1e1d1c",
          700: "#2a2827",
        },
        brand: {
          red: "#c92524",
          dark: "#8b1514",
        },
        apple: {
          gray: "#f5f5f7",
          subtle: "#fbfbfd",
          white: "#ffffff",
          text: "#1d1d1f",
          subtext: "#6e6e73",
          subtext2: "#86868b",
          link: "#0071e3",
          "link-hover": "#0077ed",
          border: "#d2d2d7",
        },
      },
      maxWidth: {
        apple: "61rem",
      },
      boxShadow: {
        nav: "0 8px 32px rgba(0,0,0,0.35), 0 0 0 1px rgba(255,255,255,0.06)",
        card: "0 4px 24px rgba(0,0,0,0.25)",
        apple:
          "0 0 0 1px rgba(0,0,0,0.03), 0 1px 2px rgba(0,0,0,0.04), 0 10px 28px rgba(0,0,0,0.07)",
        "apple-md":
          "0 0 0 1px rgba(0,0,0,0.04), 0 2px 4px rgba(0,0,0,0.04), 0 14px 36px rgba(0,0,0,0.09)",
        "apple-lg":
          "0 0 0 1px rgba(0,0,0,0.045), 0 4px 8px rgba(0,0,0,0.05), 0 20px 48px rgba(0,0,0,0.11)",
      },
      backgroundImage: {
        "grid-fade":
          "radial-gradient(ellipse 80% 50% at 50% -20%, rgba(201,37,36,0.15), transparent)",
      },
    },
  },
  plugins: [],
};
