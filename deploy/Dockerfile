FROM node:22-bookworm-slim AS build
WORKDIR /site
COPY web/package*.json ./
RUN npm ci
COPY web/ .
ARG VITE_SUPABASE_URL
ARG VITE_SUPABASE_PUBLISHABLE_KEY
ARG VITE_SITE_URL
ENV VITE_API_BASE_URL=/api
RUN npm run build

FROM caddy:2-alpine
COPY --from=build /site/dist /srv
COPY deploy/Caddyfile /etc/caddy/Caddyfile
