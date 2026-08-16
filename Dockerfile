# EduNova ERP backend — pilot container (TECH act A2)
# Board decision 2026-08-14 (Decision A). Minimal pilot packaging only.
# Secrets are NEVER committed: all values come from the environment.
FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Dependencies first (layer caching)
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY backend/ ./

# Health check follows the application's existing convention
# (runbook §6: GET /health -> {"status":"OK",...})
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
