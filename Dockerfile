# Multi-stage build: compile the admin panel (Vite/React), then run the
# FastAPI backend, which serves that compiled admin panel as static files
# under /api/admin (see backend/server.py and backend/config.ADMIN_DIR).

FROM node:20-slim AS admin-build
WORKDIR /app/admin-panel
COPY admin-panel/package.json admin-panel/package-lock.json ./
RUN npm ci
COPY admin-panel/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=admin-build /app/admin-panel/dist /app/admin-panel/dist

EXPOSE 8000
# --proxy-headers makes uvicorn trust Render's X-Forwarded-Proto, so
# request.url.scheme correctly reports "https" (Render terminates TLS at
# its edge and forwards plain HTTP to the container) - the admin panel's
# auth cookies rely on this to get the Secure flag in production. Safe to
# trust unconditionally here since Render's router is the only thing that
# can reach this container.
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
