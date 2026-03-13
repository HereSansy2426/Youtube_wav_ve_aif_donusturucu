/**
 * SoundConvert — Frontend Logic
 * Spotify URL → WAV/AIF dönüştürücü
 */

(function () {
    'use strict';

    // DOM Elements
    const spotifyUrlInput = document.getElementById('spotifyUrl');
    const pasteBtn = document.getElementById('pasteBtn');
    const urlError = document.getElementById('urlError');
    const convertBtn = document.getElementById('convertBtn');
    const progressSection = document.getElementById('progressSection');
    const progressStatus = document.getElementById('progressStatus');
    const progressPercent = document.getElementById('progressPercent');
    const progressBar = document.getElementById('progressBar');
    const progressDetails = document.getElementById('progressDetails');
    const resultSection = document.getElementById('resultSection');
    const resultSongName = document.getElementById('resultSongName');
    const downloadButtons = document.getElementById('downloadButtons');
    const errorSection = document.getElementById('errorSection');
    const errorMessage = document.getElementById('errorMessage');
    const retryBtn = document.getElementById('retryBtn');

    let currentTaskId = null;
    let pollInterval = null;

    // ===========================
    // URL Validation
    // ===========================
    function isValidSpotifyUrl(url) {
        return /^https?:\/\/open\.spotify\.com\/(intl-[a-z]{2}\/)?track\/[a-zA-Z0-9]+/.test(url.trim());
    }

    function showUrlError(message) {
        urlError.textContent = message;
        urlError.classList.add('visible');
    }

    function hideUrlError() {
        urlError.textContent = '';
        urlError.classList.remove('visible');
    }

    // ===========================
    // Get Selected Formats
    // ===========================
    function getSelectedFormats() {
        const checkboxes = document.querySelectorAll('input[name="format"]:checked');
        return Array.from(checkboxes).map(cb => cb.value);
    }

    // ===========================
    // State Management
    // ===========================
    function resetUI() {
        progressSection.style.display = 'none';
        resultSection.style.display = 'none';
        errorSection.style.display = 'none';
        convertBtn.classList.remove('loading');
        convertBtn.disabled = false;
    }

    function showProgress() {
        resetUI();
        progressSection.style.display = 'block';
        convertBtn.classList.add('loading');
        convertBtn.disabled = true;
    }

    function updateProgress(progress, status, details) {
        progressBar.style.width = progress + '%';
        progressPercent.textContent = progress + '%';
        if (status) progressStatus.textContent = status;
        if (details) progressDetails.textContent = details;
    }

    function showResult(songName, files) {
        resetUI();
        resultSection.style.display = 'block';
        resultSongName.textContent = songName;

        downloadButtons.innerHTML = '';
        files.forEach(file => {
            const formatClass = file.format.toLowerCase();
            const btn = document.createElement('a');
            btn.href = file.download_url;
            btn.className = `download-btn ${formatClass}`;
            btn.download = file.filename;
            btn.innerHTML = `
                <div class="dl-icon">${file.format[0]}</div>
                <div class="dl-info">
                    <span class="dl-filename">${file.filename}</span>
                    <span class="dl-format">${file.format} · Sıkıştırmasız · PCM 24-bit</span>
                </div>
                <div class="dl-arrow">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                        <polyline points="7 10 12 15 17 10"/>
                        <line x1="12" y1="15" x2="12" y2="3"/>
                    </svg>
                </div>
            `;
            downloadButtons.appendChild(btn);
        });
    }

    function showError(message) {
        resetUI();
        errorSection.style.display = 'block';
        errorMessage.textContent = message;
    }

    // ===========================
    // API Calls
    // ===========================
    async function startConversion() {
        const url = spotifyUrlInput.value.trim();
        const formats = getSelectedFormats();

        // Validate
        if (!url) {
            showUrlError('Lütfen bir Spotify şarkı linki yapıştırın');
            spotifyUrlInput.focus();
            return;
        }

        if (!isValidSpotifyUrl(url)) {
            showUrlError('Geçersiz Spotify URL\'si. Örn: https://open.spotify.com/track/...');
            return;
        }

        if (formats.length === 0) {
            showUrlError('En az bir format seçmelisiniz');
            return;
        }

        hideUrlError();
        showProgress();
        updateProgress(5, 'Başlatılıyor...', 'Sunucuya bağlanılıyor...');

        try {
            const response = await fetch('/api/convert', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url, formats }),
            });

            const data = await response.json();

            if (!response.ok) {
                showError(data.error || 'Bir hata oluştu');
                return;
            }

            currentTaskId = data.task_id;
            updateProgress(10, 'İşleniyor...', 'Şarkı indiriliyor ve dönüştürülüyor...');

            // Durum kontrolü başlat
            startPolling();

        } catch (err) {
            showError('Sunucuya bağlanılamadı. Sunucunun çalıştığından emin olun.');
        }
    }

    function startPolling() {
        if (pollInterval) clearInterval(pollInterval);

        pollInterval = setInterval(async () => {
            try {
                const response = await fetch(`/api/status/${currentTaskId}`);
                const data = await response.json();

                if (data.status === 'processing') {
                    updateProgress(
                        data.progress || 10,
                        null,
                        data.message
                    );
                } else if (data.status === 'completed') {
                    clearInterval(pollInterval);
                    pollInterval = null;
                    updateProgress(100, 'Tamamlandı!', data.message);

                    // Kısa gecikme ile sonucu göster
                    setTimeout(() => {
                        showResult(data.song_name || 'Şarkı', data.files || []);
                    }, 500);

                } else if (data.status === 'error') {
                    clearInterval(pollInterval);
                    pollInterval = null;
                    showError(data.message || 'Bilinmeyen bir hata oluştu');
                }

            } catch (err) {
                clearInterval(pollInterval);
                pollInterval = null;
                showError('Bağlantı koptu. Lütfen tekrar deneyin.');
            }
        }, 1500);
    }

    // ===========================
    // Event Listeners
    // ===========================
    convertBtn.addEventListener('click', startConversion);

    // Enter ile dönüştür
    spotifyUrlInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            startConversion();
        }
        hideUrlError();
    });

    // Yapıştır butonu
    pasteBtn.addEventListener('click', async () => {
        try {
            const text = await navigator.clipboard.readText();
            spotifyUrlInput.value = text;
            hideUrlError();
            spotifyUrlInput.focus();
        } catch (err) {
            // Clipboard izni yoksa focus'la
            spotifyUrlInput.focus();
        }
    });

    // Tekrar dene
    retryBtn.addEventListener('click', () => {
        resetUI();
        spotifyUrlInput.focus();
    });

    // URL input focus efekti
    spotifyUrlInput.addEventListener('input', () => {
        hideUrlError();
    });

    // Format seçimi - en az biri seçili olmalı
    document.querySelectorAll('input[name="format"]').forEach(checkbox => {
        checkbox.addEventListener('change', () => {
            const formats = getSelectedFormats();
            if (formats.length === 0) {
                // Son tıklananı geri aç
                checkbox.checked = true;
            }
        });
    });

})();
