# Caddy image that (1) builds the React frontend, (2) bundles it as static
# files, and (3) includes the rate-limit module. One container serves the SPA
# and reverse-proxies /api/* to the backend.

# --- Stage 1: build the Vite frontend ---------------------------------------
FROM node:20-alpine AS frontend
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# Same-origin API: the app calls /api/... which Caddy proxies to the backend.
ARG VITE_API_BASE_URL=/api
ARG VITE_TEAM_ID=movie-recommendation-team
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL \
    VITE_TEAM_ID=$VITE_TEAM_ID
RUN npm run build

# --- Stage 2: compile Caddy with the rate limiter ---------------------------
FROM caddy:2-builder AS builder
RUN xcaddy build --with github.com/mholt/caddy-ratelimit

# --- Stage 3: final image ---------------------------------------------------
FROM caddy:2
COPY --from=builder /usr/bin/caddy /usr/bin/caddy
COPY --from=frontend /app/dist /srv
