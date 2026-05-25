import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev: Vite on :5173, proxies /api/* to FastAPI on :4000.
// Build: outputs to dist/, which FastAPI's StaticFiles mount will serve.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:4000",
        changeOrigin: false,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: true,
  },
});
