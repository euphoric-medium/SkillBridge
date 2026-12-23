import { fileURLToPath, URL } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  server: {
    port: 5173,
    strictPort: true, // the backend's CORS_ORIGINS allows exactly this origin
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.js"],
    env: { VITE_API_BASE_URL: "http://api.test" },
    css: { modules: { classNameStrategy: "non-scoped" } },
  },
});
