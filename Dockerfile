FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py index.html manifest.webmanifest sw.js icon-192.png icon-512.png apple-touch-icon.png ./
RUN mkdir -p downloads && useradd -m appuser && chown -R appuser /app
USER appuser
ENV PORT=8080
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD curl -f http://127.0.0.1:${PORT}/health || exit 1
CMD ["python", "app.py"]
