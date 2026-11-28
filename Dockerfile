FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# Install system utilities
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# Copy source modules required for testing
COPY config.py .
COPY core/ core/
COPY database/ database/
COPY learner/ learner/
COPY data_engine/ data_engine/
COPY ai/ ai/
COPY data/sample/ data/sample/
COPY tests/ tests/

RUN mkdir -p /app/data/uploads /app/data/temporary /app/exports

CMD ["pytest", "-v"]
