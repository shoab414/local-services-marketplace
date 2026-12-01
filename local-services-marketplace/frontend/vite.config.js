import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The backend allows http://127.0.0.1:5500 (see FRONTEND_ORIGIN), so the dev server must use port 5500.
export default defineConfig({
  plugins: [react()],
  server: { host: "127.0.0.1", port: 5500, strictPort: true },
  preview: { host: "127.0.0.1", port: 5500, strictPort: true },
});
