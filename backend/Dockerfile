FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Bağımlılıklar önce (katman önbelleği için); sürümler requirements.txt'te sabit
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app

# Root olmayan kullanıcı
RUN addgroup --system --gid 1001 appgroup && \
    adduser --system --uid 1001 --ingroup appgroup appuser && \
    mkdir -p /app/.runtime && chown appuser:appgroup /app/.runtime
USER appuser

ENV PORT=8080 \
    ENVIRONMENT=production

EXPOSE 8080

# FastAPI CLI (uvicorn tabanlı). Bulut ortamı PORT değişkenini enjekte eder.
CMD ["sh", "-c", "exec fastapi run app/main.py --host 0.0.0.0 --port ${PORT} --workers 2 --proxy-headers"]
