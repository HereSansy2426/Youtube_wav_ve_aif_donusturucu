# Spotify → WAV/AIF Dönüştürücü 🎵

Bu proje, Spotify linklerini alarak şarkıları en yüksek kalitede (24-bit, 48kHz Stüdyo Kalitesi) WAV veya AIF formatlarına dönüştüren bir web uygulamasıdır. Backend Python (Flask) ile, frontend ise saf HTML/JS/CSS (özelleştirilmiş arayüz) ile geliştirilmiştir.

## ✨ Özellikler

- **Yüksek Kaliteli Ses:** Tüm indirmeler `yt-dlp` ile YouTube üzerinden en yüksek kalitede alınır (re-encoding olmadan önbelleğe indirilir) ve `ffmpeg` ile PCM 24-bit 48kHz stereo (WAV/AIF) formatına stüdyo kalitesinde dönüştürülür.
- **Kullanımı Kolay Modern Web Arayüzü:** Basit ve şık arayüz ile Spotify şarkı linkini yapıştırıp anında indirmeye başlayabilirsiniz.
- **Asenkron İşlemler:** İndirme ve dönüştürme işlemleri arka planda threading kullanılarak yapılır; böylece sayfa donmadan ilerlemeyi yüzdelik olarak (gerçek zamanlı) görebilirsiniz.
- **Otomatik Temizlik (Garbage Collection):** Sunucuda yer kaplamaması için dönüştürülen dosyalar belirli bir süre (varsayılan: 10 dakika) sonra otomatik olarak silinir.
- **Güvenlik & Rate Limiting:** IP başına dakikada maksimum dönüştürme isteğine bir sınırlama getirilerek (Rate Limiting) sistemin kötü amaçlı kullanımları (API spamlama) engellenir.
- **Docker & Production Hazır:** `Dockerfile`, `docker-compose.yml` ve Gunicorn konfigürasyonu ile tek komutla her yere (VPS vb.) kolayca deploy edilebilir.

## 🚀 Kurulum (Lokal - Ortam)

### Ön Koşullar

Bilgisayarınızda veya sunucunuzda aşağıdaki araçların yüklü olduğundan emin olun:
- [Python 3.8+](https://www.python.org/downloads/)
- [FFmpeg](https://ffmpeg.org/download.html) (Sistem PATH'ine ekli olmalıdır)
- [yt-dlp](https://github.com/yt-dlp/yt-dlp)

### Adımlar

1. **Projeyi klonlayın:**
```bash
git clone https://github.com/kullaniciadi/spotify-wav-converter.git
cd spotify-wav-converter
```

2. **Kütüphaneleri yükleyin:**
```bash
pip install -r requirements.txt
```

3. **Uygulamayı başlatın (Geliştirici Modu):**
```bash
python app.py
```
*Uygulama varsayılan olarak `http://localhost:8080` adresinde çalışacaktır.*

## 🐳 Docker ile Kurulum (Production)

Proje üretime (production) hazır, optimize edilmiş bir Docker konfigürasyonu içerir. En güvenli ve sorunsuz çalıştırma yöntemi budur.

```bash
docker compose up -d --build
```

Bu komut, uygulamanızı `http://localhost:8080` adresinde, production server olan Gunicorn üzerinde ayağa kaldırır. Ayrıntılı dağıtım seçenekleri için `DEPLOY.md` dosyasına da göz atabilirsiniz.

## 🛠 Kullanılan Teknolojiler

- **Backend:** Python 3, Flask, Flask-CORS, Gunicorn
- **Ses İşleme & İndirme:** FFmpeg, yt-dlp, subprocess
- **Frontend:** HTML5, modern CSS3 (Glassmorphism), Vanilla JavaScript (Gerçek zamanlı animasyonlu progress bar)
- **Deployment & Ops:** Docker, Docker Compose

## 🤝 Katkıda Bulunma

Bu projeyi geliştirmek isterseniz "Pull Request" göndermekten veya bir "Issue" açmaktan çekinmeyin! Fikirleriniz ve katkılarınız her zaman değerlidir.

## ⚠️ Yasal Uyarı

Bu proje sadece **eğitim** ve bireysel yedekleme amacıyla yapılmıştır. Lütfen telif hakkıyla korunan içerikleri izinsiz olarak indirmeyin, yayınlamayın veya para kazanma amacıyla dağıtmayın. Geliştirici, kullanıcıların yaptığı işlemlerden sorumlu tutulamaz.
