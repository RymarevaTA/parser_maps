FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update -o Acquire::Retries=5 && apt-get install -y \
    curl \
    wget \
    gnupg \
    unzip \
    xvfb \
    chromium \
    chromium-driver \
    fonts-liberation \
    libnss3 \
    libatk-bridge2.0-0 \
    libdrm2 \
    libxkbcommon0 \
    libgtk-3-0 \
    libgbm1 \
    libasound2 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./

# ВАЖНО! внимательно изучить, где сбор контейнера - использвать соответственный URL python
RUN python -m pip install --upgrade pip setuptools wheel && \
    python -m pip install \
    --no-cache-dir \
    --default-timeout=120 \
    --retries 10 \
    --index-url https://pypi.org/simple \
    -r requirements.txt

COPY . .

RUN chmod +x /app/docker/entrypoint.sh

ENTRYPOINT ["/app/docker/entrypoint.sh"]