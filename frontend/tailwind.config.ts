import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: { 700: "#1a2a52", 800: "#122042", 900: "#0b1730", 950: "#070f20" },
      },
      boxShadow: { soft: "0 10px 30px -12px rgba(0,0,0,0.6)" },
    },
  },
  plugins: [],
};
export default config;
