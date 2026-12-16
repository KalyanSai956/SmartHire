# RoleVellum friends beta on Render

## 1. Create a private repository

Extract rolevellum-render.zip into an empty folder. Use GitHub Desktop to create a repository in that folder. Commit the extracted files, then publish with **Keep this code private** selected. Check that render.yaml, requirements.txt, backend, deploy and web appear directly at the repository root. Keep both .env.example templates. Never commit actual .env files, private keys or resumes.

The same repository serves the browser and the API. The website will be public. Anyone with the URL can sign up, including people outside your test group.

## 2. Create one web service

In [Render](https://dashboard.render.com/) select **New > Blueprint**. Connect the private repository and review render.yaml. Check that it creates just one Docker web service on the Free plan. The default region is Singapore. Choose a region near your Supabase project if appropriate. If Render requires a payment method or shows a charge you cannot accept, stop before creating the service.

The [Blueprint](https://render.com/docs/blueprint-spec) asks for these six settings on initial creation. Paste each existing value privately in the Render dashboard. Copy values without quotes or the variable name.

| Render variable | Where to find its value |
| --- | --- |
| SUPABASE_URL | Original project root .env |
| VITE_SUPABASE_URL | Same value as SUPABASE_URL |
| VITE_SUPABASE_PUBLISHABLE_KEY | Original web/.env, public publishable or legacy anon key |
| DATABASE_URL | Original root .env, session pooler on port 5432 with sslmode=require |
| SUPABASE_SERVICE_ROLE_KEY | Original root .env, server-only account deletion key |
| USAGE_SECRET | Original root .env, keep unchanged to preserve monthly usage |

Only public values belong in VITE variables. Keep the same Supabase project. If that project uses legacy HS256 signing, set SUPABASE_JWT_SECRET privately in Render. Asymmetric signing uses the project's JWKS. Existing projects with the three RoleVellum tables need no new migration. Only for a fresh database, review and apply backend/schema.sql as the table owner.

Deploy and copy the assigned HTTPS site address. Do not set VITE_API_BASE_URL. The API uses the same site. Manual deploys are enabled. For future releases push the new commit and use Manual Deploy in the Render dashboard.

## 3. Configure sign-in and link previews

Replace SITE below with the entire assigned HTTPS address, without a trailing slash.

1. In Supabase Authentication > [URL Configuration](https://supabase.com/docs/guides/auth/redirect-urls), set Site URL to SITE and add SITE/rewrite to Redirect URLs. Keep http://localhost:5173/rewrite if you still develop locally.
2. Keep Google and Email enabled in Supabase. In Google Cloud add SITE to authorized JavaScript origins. Keep the OAuth callback URL from Supabase as the authorized redirect URI. If Google sign-in is restricted to test users, add your friends as testers.
3. For public email signup, configure [custom SMTP](https://supabase.com/docs/guides/auth/auth-smtp) and enable Confirm Email. Test with a non-team address. Auto-confirm allows people to register addresses they do not own. Supabase's built-in mail service restricts recipients.
4. Set WEB_ORIGIN and VITE_SITE_URL to SITE in Render. Rebuild so the generated social preview uses the deployed URL. Check SITE/rolevellum-preview.png.
5. Open SITE/api/health. Expect a JSON response with status ok. Open SITE/history directly while signed out to verify the app loads. SITE/api/usage should return 401 while signed out.

## 4. Check the first real session

Use a separate test account and a synthetic or redacted resume. Test both login methods, one PDF and one DOCX, one confirmed metric, a skipped question, rejection of a change, both PDF downloads and history after signing out and back in. Check one account cannot open another account's result. Verify the two-run limit and reset date. Only delete a disposable account when testing deletion.

Start with a few friends. Ask for file type, approximate wait, any missing or invented facts, confusing suggestions and whether they would use the output. Ask them to redact screenshots and never share credentials. Review errors and memory on Render before posting on LinkedIn or Product Hunt.

## Operating limits

- [Render Free](https://render.com/docs/free) spins down after 15 idle minutes. A first visit can be slow. The worker processes one heavy request at a time, with four waiting up to 45 seconds each. Excess or expired requests get a retry message before quota reservation. The in-memory wait list ends on restart.
- The image includes the pinned MiniLM ONNX model and local grammar patterns. It excludes PyTorch and the LanguageTool Java service. The score is computed in Python.
- Groq is optional and disabled by default. No Groq key or payment setup is needed for this beta. The configured model is llama-3.3-70b-versatile. If unavailable, local rewriting continues. To enable generation later, first confirm model access. Set GROQ_API_KEY privately and replace the zero GROQ_DAILY_USD and GROQ_MAX_CALL_USD values with approved positive amounts. The app reserves the configured maximum per call. Choose a conservative per-call amount. This is an application budget, not a provider billing guarantee.
- Database usage is shared with your existing project. Keep USAGE_SECRET unchanged and never run local benchmark scripts against the live database.
