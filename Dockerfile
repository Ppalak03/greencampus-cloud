FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first so Docker can cache this layer
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Run as a normal user, not as root
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 10000

# One worker (the login-lockout counter lives in memory) with several threads.
# The hosting platform provides PORT; 10000 is the fallback.
CMD ["sh", "-c", "gunicorn run:app --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 4 --timeout 120 --access-logfile -"]