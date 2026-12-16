import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const site =
    env.VITE_SITE_URL ||
    (env.VERCEL_PROJECT_PRODUCTION_URL
      ? "https://" + env.VERCEL_PROJECT_PRODUCTION_URL
      : "");
  const origin = site ? new URL(site).origin : "";
  return {
    plugins: [
      react(),
      {
        name: "public-preview",
        transformIndexHtml(html) {
          return html.replaceAll(
            "__SHARE_CARD__",
            origin + "/rolevellum-preview.png",
          );
        },
      },
    ],
    server: {
      port: 5173,
      proxy: {
        "/api": { target: "http://127.0.0.1:8000", changeOrigin: true },
      },
    },
  };
});
