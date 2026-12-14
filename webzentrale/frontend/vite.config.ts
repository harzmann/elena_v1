import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import buildIdentity from "./tools/build-identity.mjs";
export default defineConfig({
  plugins: [react(), buildIdentity()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target: "http://127.0.0.1:8000", ws: true },
      "/health": "http://127.0.0.1:8000",
    },
  },
  build: { chunkSizeWarningLimit: 650 },
});
