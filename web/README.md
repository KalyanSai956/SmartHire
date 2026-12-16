# RoleVellum frontend

Merge .env.example into a local .env file in this directory. Set VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY. Use /api locally for the Vite proxy to localhost port 8000. Set VITE_API_BASE_URL to the public HTTPS API origin ending in /api for a separate production deployment.

Run `npm ci`, then `npm run dev`. Run `npm run build` for production. Serve dist with SPA fallback to index.html. If using a same-origin API, route /api to FastAPI ahead of the fallback.

Use only publishable configuration here. Keep the database connection, service role key, Groq key and usage secret on the server.

## Before public launch

Set VITE_SITE_URL to the production HTTPS origin and rebuild for absolute social card URLs. Vercel deployments can also supply VERCEL_PROJECT_PRODUCTION_URL. The 1200 ? 630 preview uses a fictional example. Configure both the production /rewrite redirect in Supabase and the public origin in Google Cloud. Set WEB_ORIGIN on the API to that same frontend origin. Verify both login methods, a new account, a returning account, downloads, and deletion with a disposable account. Keep the synthetic test service off public infrastructure.
