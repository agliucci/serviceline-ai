FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl \
  && rm -rf /var/lib/apt/lists/*

# Hatchling needs the package sources at install time.
COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir .

COPY alembic.ini ./
COPY alembic ./alembic

EXPOSE 8000

# Railway: set PROCESS_ROLE=api|worker
CMD ["sh", "-c", "if [ \"$PROCESS_ROLE\" = \"worker\" ]; then periodiq app.tasks.broker & exec dramatiq app.tasks.broker --processes 1 --threads 8; else uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}; fi"]
