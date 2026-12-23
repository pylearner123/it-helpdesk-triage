# Stage 1: build the React dashboard
FROM node:22-alpine AS frontend
WORKDIR /dashboard
COPY dashboard/package*.json ./
RUN npm ci
COPY dashboard/ ./
RUN npm run build

# Stage 2: Python API and poller runtime
FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
ENV PATH="/app/.venv/bin:$PATH"
COPY app/ ./app/
COPY knowledge_base/ ./knowledge_base/
COPY scripts/ ./scripts/
COPY --from=frontend /dashboard/dist ./dashboard/dist
EXPOSE 8080
CMD ["fastapi", "run", "app/main.py", "--host", "0.0.0.0", "--port", "8080"]
