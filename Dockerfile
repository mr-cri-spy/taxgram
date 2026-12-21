# Build the React workspace.
FROM node:22-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Run the API and serve the compiled workspace from the same origin.
FROM python:3.12-slim AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    poppler-utils tesseract-ocr tesseract-ocr-eng fonts-liberation util-linux \
    && rm -rf /var/lib/apt/lists/*
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TAXGRAM_FRONTEND_DIST=/app/frontend-dist
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ ./src/
RUN pip install --no-cache-dir .
COPY --from=frontend-build /app/frontend/dist/ ./frontend-dist/
EXPOSE 8000
CMD ["sh", "-c", "uvicorn taxgram.api:app --host 0.0.0.0 --port ${PORT:-8000}"]
