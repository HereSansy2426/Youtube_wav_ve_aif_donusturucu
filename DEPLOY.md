# SoundConvert — Deployment Rehberi

Spotify şarkılarını WAV/AIF'e dönüştüren bu uygulamayı bir sunucuya kurmak için adım adım rehber.

---

## Gereksinimler

| Bileşen | Minimum | Önerilen |
|---------|---------|----------|
| CPU | 1 vCPU | 2 vCPU |
| RAM | 1 GB | 2 GB |
| Disk | 10 GB | 20 GB |
| OS | Ubuntu 22.04+ | Ubuntu 24.04 |
| Docker | 24.0+ | En güncel |

---

## Yöntem 1: Docker ile Kurulum (Önerilen) ⭐

### Adım 1: Sunucu Kirala

**Hetzner Cloud** (en uygun seçenek):
1. https://www.hetzner.com/cloud adresine git
2. Hesap oluştur (kredi kartı veya PayPal ile)
3. Yeni proje oluştur
4. **CX22** planını seç (2 vCPU, 4GB RAM, ~€4.5/ay)
5. İşletim sistemi: **Ubuntu 24.04**
6. SSH key ekle veya kök şifre belirle
7. Sunucuyu oluştur → IP adresini not al

### Adım 2: Sunucuya Bağlan

```bash
ssh root@SUNUCU_IP_ADRESI
```

### Adım 3: Docker Kur

```bash
# Docker kurulum scripti
curl -fsSL https://get.docker.com | sh

# Docker'ın çalıştığını doğrula
docker --version
```

### Adım 4: Uygulama Dosyalarını Yükle

**Yerel bilgisayarından sunucuya kopyala:**

```bash
# Yerel bilgisayarında çalıştır (Terminal'de)
scp -r ~/Desktop/Egecigim\ icin\ aif\ ve\ waw\ donusturucu root@SUNUCU_IP_ADRESI:/opt/soundconvert
```

### Adım 5: Uygulamayı Başlat

```bash
# Sunucuda çalıştır
cd /opt/soundconvert
docker compose up -d --build
```

### Adım 6: Test Et

Tarayıcıda aç:
```
http://SUNUCU_IP_ADRESI:8080
```

### Yönetim Komutları

```bash
# Durumu kontrol et
docker compose ps

# Logları izle
docker compose logs -f

# Durdur
docker compose down

# Güncelleme sonrası yeniden başlat
docker compose up -d --build

# Geçici dosyaları temizle
docker exec soundconvert rm -rf /app/downloads/* /app/output/*
```

---

## Yöntem 2: Docker Olmadan Manuel Kurulum

### Adım 1-2: Aynı (Sunucu kirala + bağlan)

### Adım 3: Bağımlılıkları Kur

```bash
# Sistem güncellemeleri
apt update && apt upgrade -y

# Python ve ffmpeg kur
apt install -y python3 python3-pip python3-venv ffmpeg

# Uygulama dizini
mkdir -p /opt/soundconvert
```

### Adım 4: Dosyaları Yükle

```bash
# Yerel bilgisayarından
scp -r ~/Desktop/Egecigim\ icin\ aif\ ve\ waw\ donusturucu/* root@SUNUCU_IP_ADRESI:/opt/soundconvert/
```

### Adım 5: Python Ortamını Kur

```bash
cd /opt/soundconvert
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Adım 6: Systemd Servisi Oluştur

```bash
cat > /etc/systemd/system/soundconvert.service << 'EOF'
[Unit]
Description=SoundConvert Web App
After=network.target

[Service]
Type=notify
User=root
WorkingDirectory=/opt/soundconvert
Environment="PATH=/opt/soundconvert/venv/bin:/usr/local/bin:/usr/bin"
ExecStart=/opt/soundconvert/venv/bin/gunicorn --config gunicorn.conf.py app:app
ExecReload=/bin/kill -s HUP $MAINPID
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
```

### Adım 7: Servisi Başlat

```bash
systemctl daemon-reload
systemctl enable soundconvert
systemctl start soundconvert

# Durumu kontrol et
systemctl status soundconvert
```

---

## Domain ve SSL Ayarları (Opsiyonel)

Domain adresi almak zorunlu değildir. IP adresi ile erişebilirsiniz. Eğer domain isterseniz:

### Domain Satın Al
- **Namecheap** veya **Google Domains**'den `.com` domain al (~$10/yıl)
- Domain'in DNS ayarlarında **A kaydı** ekle → Sunucu IP adresini yaz

### Nginx Reverse Proxy + SSL

```bash
# Sunucuda çalıştır
apt install -y nginx certbot python3-certbot-nginx

# Nginx konfigürasyonu
cat > /etc/nginx/sites-available/soundconvert << 'EOF'
server {
    listen 80;
    server_name alan_adiniz.com;

    client_max_body_size 10M;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 300s;
    }
}
EOF

# Aktif et
ln -s /etc/nginx/sites-available/soundconvert /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl restart nginx

# Ücretsiz SSL sertifikası (Let's Encrypt)
certbot --nginx -d alan_adiniz.com
```

---

## Ortam Değişkenleri

| Değişken | Varsayılan | Açıklama |
|----------|-----------|----------|
| `FLASK_DEBUG` | `false` | Debug modu (production'da false) |
| `CLEANUP_AFTER` | `600` | Dosya temizleme süresi (saniye) |
| `RATE_LIMIT` | `5` | IP başına dakikada maks istek |

`docker-compose.yml` içinden değiştirilebilir:
```yaml
environment:
  - RATE_LIMIT=10
  - CLEANUP_AFTER=900
```

---

## Sorun Giderme

| Sorun | Çözüm |
|-------|-------|
| Port 8080 açılmıyor | Hetzner firewall'dan 8080 portunu aç |
| yt-dlp hatası | `pip install --upgrade yt-dlp` (güncelle) |
| Dosya indirme yavaş | Sunucu bant genişliğini kontrol et |
| Disk doldu | `rm -rf downloads/* output/*` ile temizle |
| Docker build hatası | `docker compose build --no-cache` dene |

---

## Güncelleme

Dosyaları güncelledikten sonra:

```bash
# Docker ile
cd /opt/soundconvert
docker compose up -d --build

# Manuel kurulumda
cd /opt/soundconvert
source venv/bin/activate
pip install -r requirements.txt
systemctl restart soundconvert
```
