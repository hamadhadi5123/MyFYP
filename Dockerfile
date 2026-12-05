FROM python:3.11-slim

LABEL org.opencontainers.image.title="DataMind" \
      org.opencontainers.image.version="2.0.0" \
      org.opencontainers.image.description="Capability-Preserving AI Co-Pilot for Educational Data Science" \
      org.opencontainers.image.authors="Muhammad Hamad Asghar" \
      org.opencontainers.image.source="https://github.com/hamadhadi5123/MyFYP"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    QT_QPA_PLATFORM=offscreen \
    DATABASE_PATH=/app/data/datamind.db

WORKDIR /app

# Install headless Qt6 / PySide6 and scientific runtime shared libraries
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libegl1 \
    libglib2.0-0 \
    libfontconfig1 \
    libfreetype6 \
    libdbus-1-3 \
    libx11-6 \
    libxrender1 \
    libxkbcommon0 \
    libxkbcommon-x11-0 \
    libxcb-cursor0 \
    libxcb-icccm4 \
    libxcb-image0 \
    libxcb-keysyms1 \
    libxcb-randr0 \
    libxcb-render-util0 \
    libxcb-shape0 \
    libxcb-xfixes0 \
    libnss3 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=120 --upgrade pip && \
    pip install --no-cache-dir --default-timeout=120 -r requirements.txt

# Copy full application modules & sample test datasets (zero local DB or secrets via .dockerignore)
COPY config.py conftest.py pytest.ini main.py main_desktop.py app.py README.md ./
COPY .streamlit/ .streamlit/
COPY ai/ ai/
COPY analytics/ analytics/
COPY assets/ assets/
COPY benchmark/ benchmark/
COPY core/ core/
COPY data/sample/ data/sample/
COPY data_engine/ data_engine/
COPY database/ database/
COPY learner/ learner/
COPY sample_datasets/ sample_datasets/
COPY services/ services/
COPY tests/ tests/
COPY ui/ ui/

RUN mkdir -p /app/data/uploads /app/data/temporary /app/exports /app/logs && \
    python -m compileall -q ai core database learner services ui

EXPOSE 8502

CMD ["pytest", "-p", "no:cacheprovider", "-v", "--tb=short", "tests/"]
