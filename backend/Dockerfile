# ---------- TaskFlow BACKEND image (Flask REST API) ----------
FROM python:3.12-slim

# Don't write .pyc files, print logs immediately (good for `docker logs`)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 1) Copy only requirements first -> this layer is cached until requirements change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) Copy application code
COPY app.py wsgi.py ./

# 3) Run as a non-root user (security best practice)
RUN useradd --create-home --uid 1001 appuser
USER appuser

EXPOSE 5000

# Docker marks the container healthy only when the API + DB answer
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=2)" || exit 1

# Gunicorn = production server (Flask's built-in server is only for development)
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--preload", "--access-logfile", "-", "wsgi:app"]
