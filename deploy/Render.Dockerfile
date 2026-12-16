FROM node:22-bookworm-slim AS build
WORKDIR /site
COPY web/package*.json ./
RUN npm ci
COPY web/ .
ARG VITE_SUPABASE_URL
ARG VITE_SUPABASE_PUBLISHABLE_KEY
ARG VITE_SITE_URL
ENV VITE_API_BASE_URL=/api
RUN test -n "$VITE_SUPABASE_URL" && node -e 'const k=process.env.VITE_SUPABASE_PUBLISHABLE_KEY||""; if (!k.startsWith("sb_publishable_") && !(k.split(".").length===3 && JSON.parse(Buffer.from(k.split(".")[1],"base64url")).role==="anon")) throw Error("Use a public Supabase publishable or anon key")' && npm run build

FROM python:3.11-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN sed '/^sentence-transformers/d' requirements.txt > slim.txt && pip install --no-cache-dir -r slim.txt 'onnxruntime>=1.20,<2' 'tokenizers>=0.21,<1' numpy
COPY deploy/minilm.py /app/download.py
RUN python download.py
ENV ROLE_PROFILE=render MINILM_PATH=/app/minilm LANGUAGETOOL_URL="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false MALLOC_ARENA_MAX=2
COPY backend/ backend/
COPY --from=build /site/dist /app/site
USER 10001
CMD ["sh","-c","exec uvicorn backend.render:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1 --limit-concurrency 20"]
