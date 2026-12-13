import { fileURLToPath, URL } from "node:url"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"

const thingsBoardUrl = process.env.TB_URL || "http://localhost:8080"
const proxy = {
  "/api/ws": { target: thingsBoardUrl, changeOrigin: true, ws: true },
  "/api": { target: thingsBoardUrl, changeOrigin: true },
}

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: { proxy },
  preview: { proxy },
})
