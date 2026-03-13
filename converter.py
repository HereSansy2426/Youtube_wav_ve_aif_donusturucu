"""
Spotify şarkı indirme ve WAV/AIF dönüştürme modülü.
yt-dlp ile YouTube'dan indirme, ffmpeg ile format dönüşümü yapar.
Spotify metadata'sını kullanarak YouTube'da eşleştirir.
"""

import os
import subprocess
import uuid
import re
import glob
import shutil
import json


DOWNLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "downloads")
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")


def ensure_dirs():
    """Gerekli dizinleri oluşturur."""
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def validate_spotify_url(url: str) -> bool:
    """Spotify URL'sinin geçerli olup olmadığını kontrol eder."""
    pattern = r"https?://open\.spotify\.com/(intl-[a-z]{2}/)?track/[a-zA-Z0-9]+"
    return bool(re.match(pattern, url))


def extract_track_id(url: str) -> str:
    """Spotify URL'sinden track ID'sini çıkarır."""
    match = re.search(r"track/([a-zA-Z0-9]+)", url)
    if match:
        return match.group(1)
    return None


def get_spotify_metadata(url: str) -> dict:
    """
    Spotify oEmbed API ile şarkı bilgilerini çeker.
    Kimlik doğrulama gerektirmez, ücretsizdir.
    """
    try:
        import requests

        # Spotify oEmbed — ücretsiz, API key gerektirmez
        clean_url = url.split("?")[0]  # Query parametrelerini temizle
        oembed_url = f"https://open.spotify.com/oembed?url={clean_url}"

        resp = requests.get(oembed_url, timeout=10)
        if resp.status_code != 200:
            return None

        data = resp.json()
        title = data.get("title", "")  # "Şarkı Adı by Sanatçı" formatında gelir

        # "Song by Artist" formatını parse et
        if " by " in title:
            parts = title.rsplit(" by ", 1)
            song_name = parts[0].strip()
            artist = parts[1].strip()
            search_query = f"{artist} - {song_name}"
            display_name = f"{artist} - {song_name}"
        else:
            search_query = title
            display_name = title

        return {
            "name": display_name,
            "search_query": search_query,
        }
    except Exception:
        return None


def search_and_download_from_youtube(search_query: str, task_id: str, on_progress=None) -> str:
    """
    yt-dlp kullanarak YouTube'da arama yapar ve en iyi ses kalitesinde indirir.
    Re-encoding yapmadan native formatta (opus/m4a) indirir.
    """
    ensure_dirs()
    task_download_dir = os.path.join(DOWNLOAD_DIR, task_id)
    os.makedirs(task_download_dir, exist_ok=True)

    output_template = os.path.join(task_download_dir, "%(title)s.%(ext)s")

    try:
        if on_progress:
            on_progress(30, "YouTube'da şarkı aranıyor...")

        # En yüksek kalitede ses indir — re-encoding YOK
        # bestaudio: en iyi ses stream'ini seçer (genelde opus 251 veya m4a)
        process = subprocess.Popen(
            [
                "yt-dlp",
                f"ytsearch1:{search_query}",
                "-f", "bestaudio",      # En iyi ses kalitesi
                "--no-playlist",
                "--output", output_template,
                "--newline",
                "--no-warnings",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )

        # İlerlemeyi gerçek zamanlı oku
        for line in process.stdout:
            line = line.strip()
            if "[download]" in line and "%" in line:
                pct_match = re.search(r"(\d+\.?\d*)%", line)
                if pct_match and on_progress:
                    dl_pct = float(pct_match.group(1))
                    mapped = int(30 + (dl_pct / 100) * 35)
                    on_progress(mapped, f"İndiriliyor... %{int(dl_pct)}")

        process.wait(timeout=300)

        if process.returncode != 0:
            raise Exception("yt-dlp indirme hatası")

        if on_progress:
            on_progress(70, "İndirme tamamlandı!")

        # İndirilen dosyayı bul
        downloaded_files = glob.glob(os.path.join(task_download_dir, "*.*"))
        if not downloaded_files:
            raise Exception("Dosya indirilemedi.")

        return downloaded_files[0]

    except subprocess.TimeoutExpired:
        process.kill()
        raise Exception("İndirme zaman aşımına uğradı (5 dakika)")


def convert_to_wav(input_path: str, task_id: str, song_name: str = None) -> str:
    """
    ffmpeg ile WAV formatına dönüştürür.
    PCM 24-bit, 48000 Hz, stereo — profesyonel stüdyo kalitesi.
    """
    ensure_dirs()
    task_output_dir = os.path.join(OUTPUT_DIR, task_id)
    os.makedirs(task_output_dir, exist_ok=True)

    filename = song_name or os.path.splitext(os.path.basename(input_path))[0]
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    output_path = os.path.join(task_output_dir, f"{filename}.wav")

    result = subprocess.run(
        [
            "ffmpeg",
            "-i", input_path,
            "-acodec", "pcm_s24le",  # 24-bit (daha geniş dinamik aralık)
            "-ar", "48000",          # 48kHz (stüdyo standardı)
            "-ac", "2",
            "-y",
            output_path,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )

    if result.returncode != 0:
        raise Exception(f"WAV dönüşüm hatası: {result.stderr}")

    return output_path


def convert_to_aif(input_path: str, task_id: str, song_name: str = None) -> str:
    """
    ffmpeg ile AIF (AIFF) formatına dönüştürür.
    PCM 24-bit, 48000 Hz, stereo — profesyonel stüdyo kalitesi.
    """
    ensure_dirs()
    task_output_dir = os.path.join(OUTPUT_DIR, task_id)
    os.makedirs(task_output_dir, exist_ok=True)

    filename = song_name or os.path.splitext(os.path.basename(input_path))[0]
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    output_path = os.path.join(task_output_dir, f"{filename}.aif")

    result = subprocess.run(
        [
            "ffmpeg",
            "-i", input_path,
            "-acodec", "pcm_s24be",  # 24-bit big-endian (AIFF standardı)
            "-ar", "48000",          # 48kHz (stüdyo standardı)
            "-ac", "2",
            "-f", "aiff",
            "-y",
            output_path,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )

    if result.returncode != 0:
        raise Exception(f"AIF dönüşüm hatası: {result.stderr}")

    return output_path


def cleanup_task(task_id: str):
    """Görevle ilgili geçici dosyaları temizler."""
    task_download_dir = os.path.join(DOWNLOAD_DIR, task_id)
    if os.path.exists(task_download_dir):
        shutil.rmtree(task_download_dir, ignore_errors=True)


def process_spotify_url(url: str, formats: list, on_progress=None) -> dict:
    """
    Ana dönüşüm fonksiyonu.
    Spotify URL'sini alır, YouTube'da eşleştirir, indirir ve dönüştürür.
    on_progress(percent, message) ile ilerleme bildirir.
    """
    task_id = str(uuid.uuid4())

    # 1. Spotify metadata'sını çek
    if on_progress:
        on_progress(15, "Spotify'dan şarkı bilgisi alınıyor...")

    metadata = get_spotify_metadata(url)

    if metadata:
        search_query = metadata["search_query"]
        song_name = metadata["name"]
        if on_progress:
            on_progress(20, f"Şarkı bulundu: {song_name}")
    else:
        track_id = extract_track_id(url)
        search_query = f"spotify track {track_id}"
        song_name = None
        if on_progress:
            on_progress(20, "YouTube'da aranıyor...")

    # 2. YouTube'dan indir
    downloaded_file = search_and_download_from_youtube(search_query, task_id, on_progress)

    if not song_name:
        song_name = os.path.splitext(os.path.basename(downloaded_file))[0]

    files = []

    # 3. İstenen formatlara dönüştür
    if "wav" in formats:
        if on_progress:
            on_progress(75, "WAV formatına dönüştürülüyor...")
        wav_path = convert_to_wav(downloaded_file, task_id, song_name)
        files.append({
            "format": "WAV",
            "filename": os.path.basename(wav_path),
            "path": wav_path,
        })

    if "aif" in formats:
        if on_progress:
            on_progress(85, "AIF formatına dönüştürülüyor...")
        aif_path = convert_to_aif(downloaded_file, task_id, song_name)
        files.append({
            "format": "AIF",
            "filename": os.path.basename(aif_path),
            "path": aif_path,
        })

    # 4. Temizle
    if on_progress:
        on_progress(95, "Dosyalar hazırlanıyor...")
    cleanup_task(task_id)

    return {
        "task_id": task_id,
        "song_name": song_name,
        "files": files,
    }
