<p align="center">
  <img src="assets/veyl_logo.png" width="110" alt="Veyl Logo" />
</p>

<h1 align="center">Veyl</h1>

<p align="center">
  <strong>Zero-VPN, Zero-Driver, Zero-Admin DPI Bypass &amp; Per-App Launcher for Windows</strong><br/>
  <em>VPN'siz, Sürücüsüz ve Yönetici İzni Gerektirmeyen DPI Aşma ve Uygulama Başlatıcısı (Discord &amp; Genel Kullanım)</em>
</p>

<p align="center">
  <a href="https://github.com/YokeBone/Veyl/releases/latest">
    <img src="https://img.shields.io/badge/Download-Veyl.exe%20(v2.1.1)-22C55E?style=for-the-badge&logo=windows" alt="Download Latest Release" />
  </a>
  <img src="https://img.shields.io/badge/License-MIT-6366F1?style=for-the-badge" alt="MIT License" />
  <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-0EA5E9?style=for-the-badge" alt="Windows 10/11" />
  <img src="https://img.shields.io/badge/Languages-10%20Live-F59E0B?style=for-the-badge" alt="10 Languages" />
</p>

<p align="center">
  <a href="#-english">🇬🇧 English</a> &nbsp;•&nbsp;
  <a href="#-türkçe">🇹🇷 Türkçe</a> &nbsp;•&nbsp;
  <a href="https://github.com/YokeBone/Veyl/releases/latest">⬇️ Download Veyl.exe</a>
</p>

---

## 🇬🇧 English

### What is Veyl?
**Veyl** is a lightweight, open-source Windows application that bypasses ISP **DNS blocking** and **Deep Packet Inspection (DPI)** **without using a VPN, without Cloudflare WARP, without installing kernel drivers (WinDivert / WireSock), and without Administrator privileges.**

Because Veyl uses your **own home internet connection and IP address**, you get:
- **Zero ping penalty** in games and browsers
- **Zero `HTTP 429` rate limits** (no shared VPN/WARP IP bans like Discord's *"Messages failed to load"*)
- **Zero risk of breaking Windows networking** (no virtual adapters or kernel drivers)

### Key Features
- **Per-App Mode (`.exe` Selector):** Add any Windows app (**Discord, Chrome, Edge, Brave, Firefox, Spotify, Slack, VS Code**, etc.) and launch/stop it with 1 click — other apps and games stay 100% untouched.
- **1-Click Desktop Shortcuts:** Create a standalone shortcut with the app's own icon (`--launch <id>`). Veyl runs silently in the background and automatically exits when you close the app.
- **Whole-PC Mode (Animated Toggle):** Flip one smooth toggle switch to route all Windows apps through Veyl's local engine; turning it off or closing Veyl immediately restores normal networking.
- **Fixes Discord `Checking for updates / Update Failed`:** Built-in local **TLS 1.3 updater relay** upgrades Discord's TLS 1.2 updater handshake without installing any Root CA certificate (zero MITM).
- **Dual-Protocol Local Engine:** Automatically handles both **HTTP CONNECT** and **SOCKS5** on the same local port (`127.0.0.1:18080`).
- **One-Click Red Reset Button:** Instantly reverts Windows proxy, removes auto-start, cleans app configs, and restores defaults.
- **10 Live Languages:** Switch instantly without restarting — English, Türkçe, 中文, Español, हिन्दी, العربية, Português, Русский, Deutsch, Français.
- **Start with Windows:** Optional user-level auto-start toggle in Settings (no admin required).

### How Does It Work? (Simple Explanation)
1. **Encrypted DNS (DoH):** Instead of asking your ISP's blocked/poisoned DNS server, Veyl resolves domains over encrypted HTTPS (`1.1.1.1` / fallback `8.8.8.8`).
2. **RFC-Compliant TLS Record Splitting:** End-to-end TLS 1.3 encryption is never broken or decrypted. Veyl splits only the initial `ClientHello` handshake record into two valid TLS records right across the SNI hostname — remote servers reassemble them normally, while stateful ISP DPI systems cannot read the blocked domain.
3. **Zero Kernel Drivers:** Everything runs safely in standard Windows userspace.

### Quick Start
1. Download **`Veyl.exe`** from the **[Latest Release](https://github.com/YokeBone/Veyl/releases/latest)** page.
2. Double-click `Veyl.exe` (no installation or Administrator rights required).
3. Click **`+ Add App (.exe)`** (Discord is auto-detected if installed) and press **Start**, or enable **Whole-PC Mode** for your browser and all apps.

### Run or Build from Source
Requires **Python 3.10+** on Windows:
```powershell
pip install -r requirements.txt
python -m src.app
```
To build a standalone `Veyl.exe`:
```powershell
pip install -r requirements-dev.txt
powershell -ExecutionPolicy Bypass -File .\build.ps1
```
To run tests:
```powershell
python -m unittest discover -s tests -v
```

---

## 🇹🇷 Türkçe

### Veyl Nedir?
**Veyl**, sıkı **DNS ve DPI filtrelemesi** uygulanan ağlarda bağlantı sorunlarını aşmak için geliştirilmiş; **VPN, Cloudflare WARP, çekirdek sürücüsü (WinDivert / WireSock) ve Yönetici (Admin) izni gerektirmeyen** açık kaynaklı bir Windows uygulamasıdır.

Kendi ev internetini ve kendi IP adresini kullandığı için:
- **Oyunlarda ping artışı ve hız düşüşü olmaz**
- **Discord'da `HTTP 429` ("Mesajlar yüklenemedi") hatası yaşamazsın** (ortak WARP/VPN IP yoğunluğu yok!)
- **Discord `Checking for updates / Update Failed` döngüsünü çözer**
- **İnternetinin kesilme veya ağ ayarlarının bozulma riski %0'dır** (sürücü kurmaz!)

### Öne Çıkan Özellikler
- **Sadece Seçili Uygulama Modu:** Discord, Chrome, Edge, Brave, Firefox, Spotify vb. istediğin `.exe` dosyasını ekle; **Başlat** ile aç, **Durdur** ile kapat veya **Kısayol** ile masaüstüne kendi ikonuyla tek tık kısayol koy. Diğer tüm uygulamalar ve oyunlar normal internetinden devam eder.
- **Tüm PC Trafiği Modu:** Üstteki hareketli yuvarlak düğmeyi sağa kaydırıp yeşil yaptığında tüm Windows uygulamaları (tarayıcılar dahil) Veyl'in şifreli motorundan geçer. Kapattığında veya Veyl'den çıktığında sistem anında normale döner.
- **Kırmızı Sıfırlama Butonu:** Tek tıkla Windows proxy ayarını, başlangıç kaydını ve tüm değişiklikleri temizleyip bilgisayarı varsayılan haline döndürür.
- **Windows Başlangıcında Otomatik Açılma:** Ayarlar sekmesinden tek tikle açıp kapatabilirsin (Yönetici izni istemez).
- **10 Canlı Dil Seçeneği:** Uygulamayı kapatmadan anında Türkçe, English, 中文, Español, हिन्दी, العربية, Português, Русский, Deutsch, Français arasında geçiş yapabilirsin (loglar da anında çevrilir).
- **Yardım (`?`) Butonu:** Sağ üstteki `?` butonu 4 adımda nasıl kullanılacağını özetler.

### Nasıl Çalışır?
1. **Şifreli DNS (DoH):** Alan adlarını ISS'nin engelli DNS sunucusu yerine doğrudan şifreli HTTPS (`1.1.1.1` / yedek `8.8.8.8`) üzerinden çözer.
2. **TLS Kayıt Katmanı Bölme (`TLS Record Splitting`):** Mesajların ve verilerin uçtan uca TLS 1.3 şifrelemesine hiç dokunmadan (şifre kırma / MITM yok!), yalnızca bağlantının ilk `ClientHello` kaydını RFC 8446 standardına uygun iki geçerli TLS kaydına böler. ISS'nin stateful DPI filtresi alan adını okuyamazken sunucu bağlantıyı sorunsuz kabul eder.
3. **Discord Güncelleyici TLS 1.3 Rölesi:** Discord'un açılıştaki güncelleyicisinin (`updates.discord.com`) kullandığı TLS 1.2 el sıkışmasını kök sertifika kurmadan şifreli sertifikalı TLS 1.3'e yükselterek `Update Failed` sorununu tamamen ortadan kaldırır.

### Hızlı Kurulum
1. **[Son Sürüm (Releases)](https://github.com/YokeBone/Veyl/releases/latest)** sayfasından **`Veyl.exe`** dosyasını indir.
2. Çift tıklayarak çalıştır (kurulum veya Yönetici izni gerekmez).
3. **Settings → Türkçe** seçeneğiyle anında Türkçe'ye geçebilir, Discord'u (otomatik algılanır) veya istediğin herhangi bir `.exe`'yi tek tıkla başlatabilirsin.

---

## Disclaimer / Sorumluluk Reddi
- **EN:** Veyl is an independent, open-source networking tool developed for educational and connectivity purposes. It is not affiliated with, endorsed by, or associated with Discord, Google, Mozilla, Cloudflare, or any third-party vendor. Users are responsible for complying with their local laws and terms of service.
- **TR:** Veyl, bağlantı ve eğitim amaçlı geliştirilmiş bağımsız, açık kaynaklı bir ağ aracıdır. Discord, Google, Mozilla, Cloudflare veya başka herhangi bir üçüncü taraf marka/kurumla resmi bir bağlantısı yoktur. Kullanım sorumluluğu kullanıcıya aittir.

## License / Lisans
Released under the [MIT License](LICENSE).
