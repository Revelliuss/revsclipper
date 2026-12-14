# Revs Clipper Studio v0.1 — Master Edition (`V`)

[![Revs Trilogy](https://img.shields.io/badge/Ecosystem-R%20--%20E%20--%20V%20Trilogy-9333ea.svg)](#)
[![Performance](https://img.shields.io/badge/FPS%20Impact-Zero%20Loss%20(In--Memory)-10b981.svg)](#)
[![Shell](https://img.shields.io/badge/Desktop%20Shell-PyWebView%20%2B%20Edge%20WebView2%20(120%20FPS)-06b6d4.svg)](#)
[![License](https://img.shields.io/badge/Edition-Master%20Edition%20v0.1-purple.svg)](#)

> **Revs Media Studio (`R`)** ve **Revs Novel Studio (`E`)** masaüstü ekosisteminin 3. uygulaması:  
> **`Revs Clipper Studio v0.1 — Master Edition` (`V`)**  
> Kullanıcı oyun oynarken arka planda **sıfır FPS düşüşüyle** çalışan, kısayol tuşuna basıldığında milisaniyeler içinde geriye dönük oyun klibi kaydeden, dahili stüdyo oynatıcısıyla 120 FPS akıcılıkta kare kare izleme, kayıpsız kırpma ve tek tıkla Discord'a panodan video yapıştırma imkanı sunan profesyonel oyun klipper stüdyosu.

---

## 💎 Ekosistem Standartları ve Bütünlük (`R - E - V` Üçlemesi)

| Standart | 1. Revs Media Studio (`R`) | 2. Revs Novel Studio (`E`) | 3. Revs Clipper Studio (`V`) |
| :--- | :--- | :--- | :--- |
| **İkon Harfi** | **`R`** (Neon Mor 3B) | **`E`** (Neon Mor 3B) | **`V`** (Neon Mor 3B — Yan yana `R - E - V` olur) |
| **Kütüphane Klasörü** | `%USERPROFILE%\Revs_Vi_Library` | `%USERPROFILE%\Revs_Novel_Library` | `%USERPROFILE%\Revs_Clipper_Library` |
| **Yerel Sunucu Portu** | `127.0.0.1:48750` | `127.0.0.1:48850` | `127.0.0.1:48950` (`[48950, 48951, 48952, 48953, 48954, 0]`) |
| **Sistem Klasörü** | `ProgramData\RevsMediaStudio` | `ProgramData\RevsNovelStudio` | `ProgramData\RevsClipperStudio` |
| **Masaüstü Kabuğu** | `PyWebView` + `Edge WebView2` | `PyWebView` + `Edge WebView2` | `PyWebView` + `Edge WebView2` (Çerçevesiz 120 FPS) |
| **8 Ana Tema** | `purple`, `cyan`, `oled`, `emerald`, `crimson`, `sakura`, `blue`, `amber` | `purple`, `cyan`, `oled`, `emerald`, `crimson`, `sakura`, `blue`, `amber` | `purple` (Siber Mor), `cyan` (Neon Camgöbeği), `oled` (OLED Beyaz), `emerald` (Zümrüt), `crimson` (Yakut), `sakura` (Pembe), `blue` (Mavi), `amber` (Turuncu) |

---

## ⚡ Temel Mimari ve Özellikler

### 1. Oyun Sırasında Sıfır FPS Kaybı: In-Memory Replay Buffer
* **%100 RAM Dairesel Halka Arabellek (Circular Ring Buffer):** Oyun oynarken diske (SSD/HDD) geçici video dosyası **yazılmaz**. Görüntü ve ses RAM üzerindeki dairesel arabellekte tutulur (1 dakikalık tampon ~90-120 MB RAM tüketir, **0 Disk I/O**).
* **Donanım İvmeli Kodlayıcı Otomatik Seçimi (`detect_best_hw_encoder`):** GPU üzerindeki ayrılmış donanım kodlayıcıyı otomatik seçer:
  * **NVIDIA GPU:** `h264_nvenc` (`-preset p1 -tune ll -rc cbr`)
  * **AMD GPU:** `h264_amf` (`-usage ultralowlatency -quality speed -rc cbr`)
  * **Intel GPU:** `h264_qsv` (`-preset veryfast`)
  * **Yedek (CPU):** `libx264 -preset ultrafast -tune zerolatency`
* **0.2 Saniyede Kayıpsız Birleştirme (`save_clip`):** Kullanıcı kısayol tuşuna bastığında RAM'deki son dilim `ffmpeg -f mpegts -i pipe:0 -c copy -movflags +faststart <output.mp4>` komutuna pipe edilerek **yeniden encode edilmeden (Stream Copy)** milisaniyeler içinde diske `.mp4` olarak yazılır.

### 2. Düşük Seviyeli Global Kısayol Yöneticisi (`GlobalHotkeyManager`)
* Windows Win32 Low-Level Hook (`WH_KEYBOARD_LL = 13` ve `WH_MOUSE_LL = 14`) ile oyunlar exclusive tam ekranda olsa bile tuşları yakalar.
* **Mod A (Varsayılan):** `F8` ile arayüzden seçilen sürede (15s, 30s, 45s, 60s, 120s, 180s) klip al.
* **Mod B (Süreye Özel):**
  * `F7`: Son **15 saniyeyi** kaydet
  * `F9`: Son **30 saniyeyi** kaydet
  * `F10`: Son **1 dakikayı (60 sn)** kaydet
  * `F11`: Oyun içi anlık **PNG Ekran Görüntüsü** al (panoya kopyalar)
  * `F6`: Klip zaman çizelgesine **"Vuruş İşareti (💎 Marker)"** bırak
  * `Alt+M`: Mikrofon kaydını anlık Aç / Kapat
  * `Mouse 4 / Mouse 5`: Oyuncu faresi yan tuşları desteği
* **Canlı Tuş Atama Arayüzü:** Ayarlar sekmesinde tuş kutusuna tıklayıp klavyeden veya fare tuşundan herhangi birine basarak tuşu anında kaydetme.

### 3. Uygulama İçi 120 FPS Video Oynatıcı & Kayıpsız Kırpma
* **HTTP 206 Partial Content (Range) Sunucusu:** `Port 48950` üzerinden büyük videolarda bile zaman çizelgesinde anında atlama (scrubbing) desteği.
* **Kare Kare İlerleme:** Klavye kısayolları `,` (önceki kare) ve `.` (sonraki kare) ile hassas vuruş analizi.
* **Elmas Vuruş İşaretleyicileri (💎 Markers):** Oyun sırasında veya oynatıcıda işaretlenen kritik anlar timeline üzerinde elmas olarak parlar, tıklanınca tam o kareye atlar.
* **1 Saniyede Kayıpsız Kırpma (`Instant Lossless Trim`):** `[I]` (Başlangıç) ve `[O]` (Bitiş) seçilerek render beklemeden 1 saniyede kırpılmış klip üretilir.
* **Tek Tıkla Panoya Kopyalama (Ctrl+V Discord):** `CF_HDROP` Windows panosu desteğiyle videoyu doğrudan panoya kopyalar; Discord, WhatsApp veya Telegram'da `Ctrl + V` yaparak gönderilebilir.
* **Discord Boyut Sıkıştırıcı:** Tek tıkla `<10 MB` veya `<25 MB` boyut sınırına donanım ivmeli olarak sıkıştırıp panoya kopyalar.

### 4. Odak Çalmayan Oyun İçi Bildirim (`No-Focus-Steal OSD`) & Sesli Onay
* Windows API (`WS_EX_NOACTIVATE | WS_EX_TOPMOST | WS_EX_TOOLWINDOW`) ile oyunu **asla Alt+Tab'a düşürmeyen** sağ üst köşe siber mor bildirim kartı ("⚡ Son 30 sn Klip Kaydedildi • Valorant").
* İki tonlu hafif siber onay sesi (`winsound` / Audio Cue).

### 5. Otomatik Oyun Algılama (`GameProcessWatcher`) ve Akıllı Disk Kotası
* Aktif pencereyi izleyerek oynanan oyunu otomatik tanır (`Valorant`, `Counter-Strike 2`, `League of Legends`, `Fortnite`, `Apex`, `GTA V` vb.) ve klipleri o oyunun klasörüne kaydeder (`Clips/Valorant/...`).
* Kütüphane boyutu belirlenen sınırı (örn: 50 GB) aştığında favori olmayan en eski klipleri otomatik temizler.

---

## 📂 Kütüphane Hiyerarşisi (`%USERPROFILE%\Revs_Clipper_Library`)

```text
C:\Users\<Kullanıcı>\Revs_Clipper_Library\
├── Clips\
│   ├── Valorant\
│   ├── Counter-Strike 2\
│   ├── League of Legends\
│   ├── Revs_Demo\
│   └── Genel_Oyun\
├── Exports\          # Kırpılmış (Trim) veya Discord için sıkıştırılmış klipler
├── Screenshots\      # Tek tuşla veya oynatıcıdan alınan PNG ekran görüntüleri
├── Thumbnails\       # Her klip için otomatik üretilen .jpg kapak görselleri
└── clips_index.json  # Tüm kliplerin meta verileri, favori durumu, marker'lar ve etiketler
```

---

## 🚀 Hızlı Başlangıç

### Gereksinimler
- Windows 10 veya Windows 11 (64-bit)
- Python 3.10+ (Sistemde Python ve FFmpeg kurulu olmalıdır)
- Python Paketleri: `pywebview`, `pillow`, `certifi`, `requests`

### Çalıştırma

1. **Doğrudan Başlatma:**
   ```bat
   Baslat.bat
   ```
   *Eksik paketleri otomatik kontrol eder, yükler ve uygulamayı başlatır.*

2. **Tek Dosya EXE Üretme:**
   ```bat
   EXE_Yapici.bat
   ```
   *PyInstaller ile `Revs_Clipper_Studio.exe` dosyasını derler, masaüstüne ve varsa bağlı drive klasörüne kopyalar.*

3. **Otomatik Test Paketini Çalıştırma:**
   ```bat
   py test_suite.py
   ```
   *HTTP Range sunucusu, örnek klip, 15s/30s klip kaydetme, kayıpsız kırpma, Discord sıkıştırma ve DOM element bütünlüğünü doğrular.*

---

## 🎨 Renk Paletleri & Temalar (Revs Media Studio Ekosistemiyle %100 Uyumlu)

1. **🟣 Siber Mor (`purple` - Varsayılan):** `#a855f7` & `#c084fc` neon ışıması.
2. **🔵 Neon Camgöbeği (`cyan`):** `#06b6d4` & `#22d3ee` neon ışıması.
3. **⚪ OLED Monokrom (`oled`):** `#ffffff` yüksek kontrastlı siyah/beyaz stili.
4. **🟢 Zümrüt Yeşili (`emerald`):** `#10b981` & `#34d399` neon ışıması.
5. **🔴 Crimson / Yakut (`crimson`):** `#f43f5e` & `#fb7185` neon ışıması.
6. **🌸 Sakura / Pembe (`sakura`):** `#ec4899` & `#f472b6` neon ışıması.
7. **🔷 Kobalt Mavisi (`blue`):** `#3b82f6` & `#60a5fa` neon ışıması.
8. **🟡 Siber Kehribar (`amber`):** `#f59e0b` & `#fbbf24` neon ışıması.

### ✨ Arka Plan Efektleri:
- **Aurora:** Kozmik kuzey ışıkları yumuşak degrade dalgası.
- **Cyber Grid:** Fütüristik perspektif ızgara animasyonu.
- **Hologram:** Tarama çizgili siber hologram efekti.
- **Sade (None):** Düz karanlık mat yüzey.

---

*Revs Clipper Studio v0.1 — Master Edition. Revs Masaüstü Ekosistemi standardına uygun olarak tasarlanmış ve optimize edilmiştir.*
