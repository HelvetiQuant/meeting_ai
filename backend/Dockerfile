# Multi-stage Dockerfile for MIP backend
# Stage "api" → FastAPI server
# Stage "worker" → Celery worker (GPU-capable)

FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    ffmpeg \
    libsndfile1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --upgrade pip "setuptools<81" wheel && \
    pip install openai-whisper==20231117 --no-build-isolation && \
    pip install -r requirements.txt

COPY . .

# ── API stage ────────────────────────────────────────────────────────────────
FROM base AS api
EXPOSE 8000
CMD ["uvicorn", "mip.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]

# ── Worker stage (Celery + GPU support) ──────────────────────────────────────
FROM base AS worker
# GPU drivers installed at runtime via nvidia container toolkit
CMD ["celery", "-A", "mip.workers.celery_app", "worker", "--loglevel=info"]
