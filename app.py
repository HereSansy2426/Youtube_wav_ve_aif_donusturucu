"""
Spotify → WAV/AIF Dönüştürücü — Flask Web Sunucusu
Production-ready konfigürasyon ile.
"""

import os
import threading
import time
import uuid
from collections import defaultdict
from functools import wraps
from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
from converter import validate_spotify_url, process_spotify_url, OUTPUT_DIR

app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app)

# ===========================
# Konfigürasyon
# ===========================
DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"

# Aktif görevlerin durumunu tutar
tasks = {}

# Dosya temizleme süresi (saniye) — 10 dakika
CLEANUP_AFTER = int(os.environ.get("CLEANUP_AFTER", 600))

# Rate limiting — IP başına dakikada maks istek
RATE_LIMIT_PER_MINUTE = int(os.environ.get("RATE_LIMIT", 5))
rate_limit_store = defaultdict(list)


# ===========================
# Rate Limiting
# ===========================
def rate_limit(f):
    """Basit IP tabanlı rate limiter."""
    @wraps(f)
    def decorated(*args, **kwargs):
        ip = request.remote_addr or "unknown"
        now = time.time()

        # Son 1 dakikadaki istekleri filtrele
        rate_limit_store[ip] = [
            t for t in rate_limit_store[ip] if now - t < 60
        ]

        if len(rate_limit_store[ip]) >= RATE_LIMIT_PER_MINUTE:
            return jsonify({
                "error": "Çok fazla istek gönderdiniz. Lütfen 1 dakika bekleyin."
            }), 429

        rate_limit_store[ip].append(now)
        return f(*args, **kwargs)
    return decorated


# ===========================
# Routes
# ===========================
@app.route("/")
def index():
    """Ana sayfa"""
    return send_from_directory("static", "index.html")


@app.route("/api/convert", methods=["POST"])
@rate_limit
def convert():
    """
    Spotify URL'sini alır ve dönüştürme işlemini başlatır.
    Body: { "url": "https://open.spotify.com/track/...", "formats": ["wav", "aif"] }
    """
    data = request.get_json()

    if not data or "url" not in data:
        return jsonify({"error": "Spotify URL'si gerekli"}), 400

    url = data["url"].strip()
    formats = data.get("formats", ["wav", "aif"])

    if not validate_spotify_url(url):
        return jsonify({"error": "Geçersiz Spotify URL'si. Lütfen bir Spotify şarkı linki yapıştırın."}), 400

    if not formats:
        return jsonify({"error": "En az bir format seçilmeli"}), 400

    task_id = str(uuid.uuid4())
    tasks[task_id] = {
        "status": "processing",
        "message": "Şarkı indiriliyor ve dönüştürülüyor...",
        "progress": 10,
        "files": [],
    }

    # Arka planda işle
    thread = threading.Thread(target=_process_task, args=(task_id, url, formats))
    thread.daemon = True
    thread.start()

    return jsonify({"task_id": task_id, "status": "processing"}), 202


def _process_task(task_id: str, url: str, formats: list):
    """Arka planda çalışan dönüştürme işlemi."""
    try:
        def on_progress(percent, message):
            """Gerçek zamanlı ilerleme güncellemesi."""
            tasks[task_id]["progress"] = percent
            tasks[task_id]["message"] = message

        on_progress(10, "Başlatılıyor...")

        result = process_spotify_url(url, formats, on_progress=on_progress)

        # İndirme bilgilerini hazırla
        download_files = []
        for f in result["files"]:
            download_files.append({
                "format": f["format"],
                "filename": f["filename"],
                "download_url": f"/api/download/{result['task_id']}/{f['filename']}",
            })

        tasks[task_id].update({
            "status": "completed",
            "progress": 100,
            "message": "Dönüşüm tamamlandı! Dosyalarınız hazır.",
            "song_name": result["song_name"],
            "files": download_files,
            "result_task_id": result["task_id"],
        })

        # Belirli süre sonra dosyaları temizle
        cleanup_thread = threading.Thread(
            target=_schedule_cleanup, args=(result["task_id"],)
        )
        cleanup_thread.daemon = True
        cleanup_thread.start()

    except Exception as e:
        tasks[task_id].update({
            "status": "error",
            "progress": 0,
            "message": f"Hata oluştu: {str(e)}",
        })


def _schedule_cleanup(result_task_id: str):
    """Belirli süre sonra çıktı dosyalarını temizler."""
    time.sleep(CLEANUP_AFTER)
    import shutil
    task_output_dir = os.path.join(OUTPUT_DIR, result_task_id)
    if os.path.exists(task_output_dir):
        shutil.rmtree(task_output_dir, ignore_errors=True)


@app.route("/api/status/<task_id>", methods=["GET"])
def get_status(task_id):
    """Görev durumunu sorgular."""
    if task_id not in tasks:
        return jsonify({"error": "Görev bulunamadı"}), 404

    return jsonify(tasks[task_id])


@app.route("/api/download/<result_task_id>/<filename>", methods=["GET"])
def download_file(result_task_id, filename):
    """Dönüştürülmüş dosyayı indirir."""
    file_path = os.path.join(OUTPUT_DIR, result_task_id, filename)

    if not os.path.exists(file_path):
        return jsonify({"error": "Dosya bulunamadı veya süresi dolmuş"}), 404

    return send_file(
        file_path,
        as_attachment=True,
        download_name=filename,
    )


@app.route("/health")
def health():
    """Health check endpoint — uygulamanın çalıştığını doğrular."""
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    os.makedirs("downloads", exist_ok=True)
    os.makedirs("output", exist_ok=True)
    app.run(debug=DEBUG, host="0.0.0.0", port=8080)
