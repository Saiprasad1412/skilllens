FROM node:22-bookworm-slim AS ui
WORKDIR /ui
ENV NEXT_TELEMETRY_DISABLED=1 NEXT_PUBLIC_HOSTED=1
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/src src
COPY frontend/public/graduate.pdf public/graduate.pdf
COPY frontend/next.config.mjs frontend/tsconfig.json frontend/tailwind.config.js frontend/postcss.config.mjs ./
RUN npm run build -- --webpack

FROM python:3.13-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 SKILLLENS_HOSTED=1 MALLOC_ARENA_MAX=2
COPY backend/requirements.lock .
RUN grep -E '^(alembic|argon2-cffi|certifi|fastapi|psycopg|psycopg-binary|pymupdf|python-docx|sqlalchemy|uvicorn)==' requirements.lock > runtime.txt \
    && pip install --no-cache-dir --only-binary=:all: -c requirements.lock -r runtime.txt
COPY backend/app backend/app
COPY backend/migrations backend/migrations
COPY backend/start.py backend/start.py
COPY alembic.ini .
COPY data/skills/aliases.txt data/skills/aliases.txt
COPY --from=ui /ui/out frontend/out
USER 65534
CMD ["python", "-m", "backend.start"]
