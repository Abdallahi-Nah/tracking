import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // maplibre-gl v6 charge un worker ESM separe: ne pas le pre-bundler
  // searoute-js (geojson-path-finder) a besoin de tinyqueue 2 au format UMD
  resolve: { alias: { tinyqueue: "tinyqueue-v2/tinyqueue.js" } },
  optimizeDeps: { exclude: ["maplibre-gl"] },
  server: { proxy: { "/api": "http://localhost:8000" } },
});
