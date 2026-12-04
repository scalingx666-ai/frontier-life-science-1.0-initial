FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake \
 && pip install --no-cache-dir numpy==2.3.4 \
 && pip install --no-cache-dir harmonypy==2.1.0 \
 && apt-get purge -y build-essential cmake && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY data /app/data
