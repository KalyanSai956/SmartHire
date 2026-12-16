# RoleVellum

RoleVellum compares a resume with a job description, asks optional questions about measurable results, and offers evidence-backed edits. Users can review changes, compare scores, and download their resume and report. The score is an estimate. Changes do not guarantee a higher score.

## Friends beta

Follow the [Render setup and launch checks](deploy/RENDER.md). The public website and private source repository are separate. Never upload local environment files or applicant documents to GitHub.

## Local development

Use Python 3.11 and Node 22. Create a virtual environment, install requirements.txt, and run npm ci inside web. For a fresh checkout, copy the two .env.example templates to .env and web/.env. Keep existing secrets when updating. Use the same Supabase project for both.

From the project root run the API in one terminal.

```powershell
.\venv\Scripts\python.exe -m uvicorn backend.main:app --port 8000
```

In another terminal run the frontend.

```powershell
Set-Location web
npm run dev
```

The Vite dev server proxies /api to localhost on port 8000. The backend uses a cached local MiniLM model or the optional compact model at MINILM_PATH. Without a model it uses keyword retrieval. Render installs the compact model at build time. A private LanguageTool server is optional. Leave LANGUAGETOOL_URL empty to use local patterns only.
