import type { Config } from "tailwindcss";
export default { content: ["./src/**/*.{ts,tsx}"],
  theme: { extend: { colors: { forest: "#14532D", amber: "#D97706", water: "#0284C7" } } } } satisfies Config;
