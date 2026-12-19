import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // maplibre-gl v6 charge un worker ESM separe: ne pas le pre-bundler
  optimizeDeps: { exclude: ["maplibre-gl"] },
  server: { proxy: { "/api": "http://localhost:8000" } },
});
