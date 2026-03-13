# ===========================
# SoundConvert Dockerfile
# ===========================
FROM python:3.12-slim

# Sistem bağımlılıkları: ffmpeg
RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Çalışma dizini
WORKDIR /app

# Python bağımlılıkları
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Uygulama dosyaları
COPY . .

# Geçici dizinler
RUN mkdir -p downloads output

# Port
EXPOSE 8080

# Gunicorn ile başlat
CMD ["gunicorn", "--config", "gunicorn.conf.py", "app:app"]
