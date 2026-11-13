# Multi-stage build: compile the admin panel (Vite/React), then run the
# FastAPI backend, which serves that compiled admin panel as static files
# under /api/admin (see backend/server.py and backend/config.ADMIN_DIR).

FROM node:20-slim AS admin-build
WORKDIR /app/admin-panel
COPY admin-panel/package.json admin-panel/package-lock.json ./
RUN npm ci
COPY admin-panel/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=admin-build /app/admin-panel/dist /app/admin-panel/dist

EXPOSE 8000
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000}"]
