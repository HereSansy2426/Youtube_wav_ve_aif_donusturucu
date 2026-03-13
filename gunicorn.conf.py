"""Gunicorn production konfigürasyonu."""

import multiprocessing

# Worker ayarları
workers = min(multiprocessing.cpu_count(), 4)  # Maks 4 worker
worker_class = "gthread"
threads = 2

# Timeout — ses indirme/dönüştürme uzun sürebilir
timeout = 300  # 5 dakika
graceful_timeout = 30

# Binding
bind = "0.0.0.0:8080"

# Logging
accesslog = "-"
errorlog = "-"
loglevel = "info"

# Güvenlik
limit_request_line = 4094
limit_request_fields = 50

# Uygulamayı preload et
preload_app = True
