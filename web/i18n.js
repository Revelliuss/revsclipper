/* ============================================================================
   Revs Clipper Studio v1.0 — Master Edition (V)
   Revs Ecosystem Unified i18n Dictionary (TR / EN)
   100% Key Parity — Zero Raw Emojis — Instant Zero-Reload Switching
   ============================================================================ */

(function () {
  'use strict';

  const DICT = {
    tr: {
      // Window & Titlebar
      resize_horizontal: 'Genişlet',
      resize_vertical: 'Yükselt',
      resize_corner: 'Boyutlandır',
      win_minimize: 'Simge Durumuna Küçült',
      win_minimize_aria: 'Küçült',
      win_maximize: 'Ekranı Kapla / Geri Yükle',
      win_maximize_aria: 'Ekranı Kapla',
      win_close: 'Kapat',

      // Sidebar
      nav_clips: 'Kliplerim',
      nav_player: 'Stüdyo Oynatıcı',
      nav_buffer: 'Kayıt & Tampon',
      nav_settings: 'Ayarlar',
      sb_live_buffer: 'CANLI ARABELLEK',
      sb_wasapi_active: 'WASAPI İzolasyon Aktif',
      sb_standard_audio: 'Standart Ses Modu',
      sb_library_btn: 'Kütüphane',
      sb_library_title: 'Kütüphane Klasörünü Aç',
      sb_quick_settings_title: 'Hızlı Ayarlar',

      // Tab 1: My Clips (Hero + Toolbar + Cards)
      hero_thumb_title: 'Stüdyo Oynatıcıda Aç',
      hero_latest_badge: 'SON KLİP',
      hero_clips_unit: 'Klip',
      hero_ready_title: 'Klip Hazır',
      hero_ready_meta: '1920x1080 • 60 FPS • Çok Kanallı Ses',
      hero_watch_trim: 'Oynat & Kırp',
      hero_copy_discord: 'Discord\'a Kopyala',
      hero_latest_fallback: 'Son Klip',
      track_3_separate: '3 Ayrı Ses Kanalı',
      track_standard: 'Standart Ses',
      track_3_badge: '3 Kanal',
      track_sys_mic_badge: 'Sistem + Mik',

      filter_all_games: 'Tüm Oyunlar',
      filter_all: 'Tümü',
      filter_15s: '15 sn',
      filter_30s: '30 sn',
      filter_60s_plus: '1 dk+',
      filter_favorites: 'Favoriler',
      filter_trimmed: 'Kırpılanlar',
      search_clips_placeholder: 'Klip ara...',
      view_grid_title: 'Izgara Görünümü',
      view_list_title: 'Liste Görünümü',
      empty_clips_title: 'Henüz Klip Bulunmuyor',
      empty_clips_desc_html: 'Oyun oynarken <strong style="color:var(--accent);">F8</strong> tuşuna basarak anında klip kaydedin.',

      card_watch_title: 'İzlemek için tıklayın',
      card_fav_title: 'Favorilere Ekle',
      card_copy_title: 'Panoya Kopyala (Ctrl+V)',
      card_rename_title: 'Yeniden Adlandır',
      card_delete_title: 'Sil',

      // Tab 2: Studio Player
      player_default_game: 'Oyun',
      player_no_clip: 'Klip Seçilmedi',
      player_rename_title: 'Klibi Yeniden Adlandır',
      player_rename_btn: 'Yeniden Adlandır',
      trim_handle_in_title: 'Kırpma Başlangıcı (Sürükle)',
      trim_handle_out_title: 'Kırpma Bitişi (Sürükle)',
      ctrl_play_title: 'Oynat / Duraklat (Space)',
      ctrl_back5_title: '5 Saniye Geri',
      ctrl_fwd5_title: '5 Saniye İleri',
      ctrl_prevframe_title: '1 Kare Geri (,)',
      ctrl_nextframe_title: '1 Kare İleri (.)',
      ctrl_mute_title: 'Sesi Kapat / Aç (M)',
      ctrl_volume_title: 'Ses Seviyesi',
      ctrl_ratio_title: 'En-Boy Oranı',
      ratio_default: 'Varsayılan',
      ratio_fit_item: 'Varsayılan (Orijinal)',
      ratio_16_9_item: '16:9 Geniş Ekran',
      ratio_21_9_item: '21:9 Sinema',
      ratio_4_3_item: '4:3 Klasik',
      ratio_fill_item: 'Ekranı Doldur',
      ratio_fill_short: 'Doldur',
      ctrl_speed_title: 'Oynatma Hızı',
      speed_025_item: '0.25x Ağır Çekim',
      speed_100_item: '1.0x Normal',
      speed_200_item: '2.0x Hızlı',
      ctrl_snapshot_title: 'Kare Yakala (PNG)',
      ctrl_fullscreen_title: 'Tam Ekran (F)',

      // Live Audio Mixer
      mix_game: 'Oyun',
      mix_discord: 'Discord',
      mix_mic: 'Mikrofon',
      mix_game_toggle_title: 'Oyun Sesini Aç/Kapat',
      mix_discord_toggle_title: 'Discord Sesini Klipten Kapat/Aç',
      mix_mic_toggle_title: 'Mikrofon Sesini Klipten Kapat/Aç',
      mix_game_vol_title: 'Oyun Sesi',
      mix_discord_vol_title: 'Discord Sesi',
      mix_mic_vol_title: 'Mikrofon Sesi',
      mix_state_on: 'AÇIK',
      mix_state_off: 'KAPALI',
      mix_summary_all_muted: 'Çıkış Sesleri: Tüm kanallar kapalı (Sessiz Video)',
      mix_summary_active: 'Çıkış Sesleri: {active}',
      mix_summary_partial: 'Çıkış Sesleri: {active} ({muted} Kapalı)',

      // Right Panel: Trim & Export
      trim_card_title: 'Kayıpsız Kırpma',
      unit_sec: 'sn',
      trim_in_label: 'Başlangıç (In)',
      trim_out_label: 'Bitiş (Out)',
      trim_set_in: '[I] Kareyi Al',
      trim_set_out: '[O] Kareyi Al',
      trim_btn_new: 'Kırp & Yeni Klip Kaydet',
      trim_btn_trimming: 'Kırpılıyor...',
      trim_btn_overwrite: 'Orijinalin Üzerine Yaz',
      trim_btn_overwriting: 'Üzerine Yazılıyor...',
      export_card_title: 'Discord & Dışa Aktarım',
      export_selected_audio: 'Seçili Seslerle Dışa Aktar',
      export_copy_clipboard: 'Panoya Kopyala (Ctrl+V)',

      // Tab 3: Capture & Buffer Center
      tampon_title: 'Kayıt & Tampon Merkezi',
      tampon_desc: 'Bellek içi 2 saniyelik keyframe arabelleği, anlık F8 yakalama ve donanım telemetrisi.',
      engine_error_default: 'Motor hatası',
      engine_error_status: 'MOTOR HATASI',
      buffer_active_status: 'REPLAY BUFFER AKTİF',
      buffer_stopped_status: 'REPLAY BUFFER KAPALI',
      buffer_ready_sub: 'Son {sec} sn RAM\'de Hazır ({segs} segment • 0 Disk I/O)',
      buffer_paused_sub: 'Arka plan kaydı duraklatıldı',
      btn_stop_buffer: 'Tamponu Durdur',
      btn_start_buffer: 'Tamponu Başlat',
      btn_capture_now: 'Şimdi Klip Al',
      btn_saving: 'Kaydediliyor...',
      default_clip_dur_label: 'Varsayılan Klip Süresi',
      default_clip_dur_hint: 'Ana klip kısayolu ({key}) basıldığında diske alınacak süre',
      dur_15s: '15 sn',
      dur_30s: '30 sn',
      dur_45s: '45 sn',
      dur_60s: '1 dk (60s)',
      dur_120s: '2 dk (120s)',

      telemetry_title: 'Donanım & Ses Telemetrisi',
      telemetry_ram_label: 'RAM Arabellek Doluluğu',
      telemetry_game_label: 'Algılanan Oyun',
      telemetry_waiting_game: 'Aktif oyun bekleniyor',
      telemetry_pid_locked: 'Süreç Kilitli (PID {pid})',
      telemetry_enc_label: 'Kodlayıcı & Yakalama',
      telemetry_audio_label: 'WASAPI Process Loopback Ses İzolasyonu',
      status_idle: 'Beklemede',
      status_sleep_waiting: 'Oyun Bekleniyor (Uyku Modu)',

      // Tab 4: Settings
      settings_title: 'Sistem Ayarları',
      settings_desc: 'Ekosistem temaları, dil tercihi, kısayollar, süreç-kilitli ses izolasyonu ve GPU kodlayıcı.',
      settings_tab_appearance: 'Görünüm & Genel',
      settings_tab_audio: 'Ses & Mikrofon',
      settings_tab_encoder: 'Kodlayıcı & Kayıt',
      settings_tab_hotkeys: 'Kısayollar',
      settings_tab_storage: 'Depolama & Kota',

      // Settings: Language
      settings_lang_title: 'Arayüz Dili',
      settings_lang_desc: 'Otomatik mod ortak Revs Ekosistemi tercihini veya Windows dilini kullanır.',
      lang_auto: 'Otomatik',

      // Settings: Themes & Ambient
      settings_theme_title: 'Arayüz Tasarım Teması',
      settings_theme_desc: 'Seçilen tema pencere başlığına, alt stüdyo dock\'una ve başlangıç karesine anında uygulanır.',
      theme_purple: 'Neon Mor',
      theme_cyan: 'Siber Camgöbeği',
      theme_oled: 'OLED Siyah',
      theme_emerald: 'Zümrüt Yeşili',
      theme_crimson: 'Yakut Kırmızısı',
      theme_sakura: 'Sakura Pembesi',
      theme_blue: 'Okyanus Mavisi',
      theme_amber: 'Kehribar Ateşi',

      settings_ambient_title: 'Menü Arka Plan Ambiyansı',
      settings_ambient_desc: 'Arka plan dokusu ve ışık efektini seçin.',
      bg_aurora_title: 'Siber Aurora',
      bg_aurora_sub: 'Renkli Işık Hale',
      bg_grid_title: 'Siber Izgara',
      bg_grid_sub: 'Geometrik Doku',
      bg_hologram_title: 'Hologram Dalgası',
      bg_hologram_sub: 'Dönen Su Damgası',
      bg_none_title: 'Sade / Mat',
      bg_none_sub: 'Düz Arka Plan',

      // Settings: Audio
      settings_audio_title: 'Çok Kanallı Ses & Süreç İzolasyonu',
      settings_game_audio_source: 'Oyun Sesi Kaynağı',
      audio_src_active_game: 'Yalnızca Aktif Oyun (Önerilen)',
      audio_src_all_except_discord: 'Tüm Sistem (Discord Hariç)',
      settings_mic_device: 'Mikrofon Kayıt Aygıtı',
      mic_auto_detect: 'Otomatik Algıla (Önerilen)',
      settings_audio_cue_label: 'Klip alındığında hafif sesli onay (Audio Cue) çal',
      settings_test_cue_btn: 'Sesi Test Et',

      // Settings: Encoder
      settings_encoder_title: 'Donanım İvmeli Kodlayıcı & 4:3 Stretched',
      settings_encoder_desc: 'Tek tıkla donanım profili ve CS2 4:3 siyah barsız yayma ayarı seçin.',
      settings_gpu_encoder: 'Video Kodlayıcı (GPU)',
      seg_auto: 'Otomatik',
      settings_resolution: 'Kayıt Çözünürlüğü',
      seg_native: 'Orijinal',
      settings_aspect_ratio: 'En-Boy Oranı (CS2 4:3)',
      seg_stretch_16_9: '4:3 → 16:9 Yay',
      seg_original_ratio: 'Orijinal Oran',
      settings_target_fps: 'Hedef FPS',
      settings_bitrate: 'Bit Hızı (Bitrate)',
      settings_only_in_game: 'Sadece bir oyun açıkken tamponu çalıştır (Masaüstünde uyku modu)',

      // Settings: Hotkeys
      settings_hotkeys_title: 'Küresel Oyun İçi Kısayollar',
      settings_hotkeys_desc: '64-bit Win32 düşük seviyeli kanca ile tam ekran oyunlarda anlık (<20 ms) tepki. Değiştirmek için karta tıklayın.',
      hk_clip_default_title: 'Ana Klip Tuşu',
      hk_clip_default_desc: 'Varsayılan sürede anında klip alır',
      hk_clip_default_modal: 'Ana Klip Tuşu (Varsayılan)',
      hk_clip_15s_title: '15 Saniyelik Klip',
      hk_clip_15s_desc: 'Son 15 saniyeyi doğrudan kaydeder',
      hk_clip_15s_modal: '15 Saniyelik Klip Tuşu',
      hk_clip_30s_title: '30 Saniyelik Klip',
      hk_clip_30s_desc: 'Son 30 saniyeyi doğrudan kaydeder',
      hk_clip_30s_modal: '30 Saniyelik Klip Tuşu',
      hk_clip_60s_title: '1 Dakikalık Klip',
      hk_clip_60s_desc: 'Son 1 dakikayı doğrudan kaydeder',
      hk_clip_60s_modal: '1 Dakikalık Klip Tuşu',
      hk_screenshot_title: 'Ekran Görüntüsü (PNG)',
      hk_screenshot_desc: 'Anlık çeker ve panoya kopyalar',
      hk_screenshot_modal: 'Ekran Görüntüsü Tuşu',
      hk_mic_toggle_title: 'Mikrofon Aç / Kapat',
      hk_mic_toggle_desc: 'Mikrofon kanalını anlık susturur',
      hk_mic_toggle_modal: 'Mikrofon Aç/Kapat Tuşu',

      // Settings: Storage
      settings_storage_title: 'Akıllı Disk Kotası (Storage Guard)',
      settings_storage_desc: 'Kota aşıldığında favori olmayan en eski klipler otomatik temizlenir.',
      settings_max_quota: 'Maksimum Disk Kotası',
      seg_unlimited: 'Sınırsız',
      settings_library_path: 'Kütüphane Konumu',
      settings_open_folder: 'Klasörü Aç',

      // Bottom Studio Dock Bar
      dock_toggle_title: 'Tamponu Başlat / Durdur',
      dock_start: 'Başlat',
      dock_stop: 'Durdur',
      dock_clip_btn: 'Klip Al',
      dock_ch_game_title: 'Oyun Ses Kanalı',
      dock_ch_game: 'Oyun',
      dock_ch_discord_title: 'Discord Ses Kanalı',
      dock_ch_discord: 'Discord',
      dock_ch_mic_title: 'Mikrofonu Anlık Aç / Kapat',
      dock_ch_mic: 'Mik',
      dock_aspect_original: 'Orijinal',

      // Modals
      modal_key_title: 'Yeni Tuşa Basın',
      modal_key_assign: 'Yeni Tuş Ata',
      modal_key_desc: 'Klavyeden bir tuşa (F8, Alt+M, Space) veya farenizin yan tuşlarına (Mouse 4 / 5) basın.',
      modal_listening: 'Dinleniyor...',
      modal_cancel: 'İptal',
      modal_confirm: 'Onayla',
      modal_save: 'Kaydet',
      modal_confirm_title: 'İşlemi Onayla',
      modal_confirm_desc: 'Bu işlemi yapmak istediğinize emin misiniz?',
      modal_rename_title: 'Klibi Yeniden Adlandır',
      modal_rename_desc: 'Klip için yeni bir başlık belirleyin:',
      modal_rename_placeholder: 'Örn: CS2 1v4 Clutch',
      modal_delete_title: 'Klibi Sil',
      modal_delete_desc: '\'{title}\' klibini kalıcı olarak silmek istediğinize emin misiniz?',
      modal_delete_ok: 'Sil',
      modal_overwrite_title: 'Üzerine Yazma Onayı',
      modal_overwrite_desc: 'Orijinal klibin kırpılmış haliyle üzerine yazılmasını onaylıyor musunuz? Bu işlem geri alınamaz.',
      modal_overwrite_ok: 'Üzerine Yaz',

      // Toasts & Dynamic Feedback
      toast_hero_copied: 'Son klip panoya kopyalandı (Ctrl+V)',
      toast_fav_added: 'Favorilere eklendi',
      toast_fav_removed: 'Favorilerden çıkarıldı',
      toast_clip_copied: 'Klip panoya kopyalandı (Ctrl+V)',
      toast_renamed: 'Yeniden adlandırıldı: {title}',
      toast_clip_deleted: 'Klip silindi',
      toast_trim_saved: 'Klip seçili ses kanallarıyla kırpıldı ve kütüphaneye eklendi',
      toast_trim_error: 'Kırpma hatası: {err}',
      toast_trim_overwritten: 'Orijinal klip kırpılarak güncellendi',
      toast_compressing_10: 'Discord için <10 MB sıkıştırılıyor...',
      toast_compressed_10: '<10 MB sıkıştırıldı ({size} MB) ve panoya kopyalandı',
      toast_compressing_25: 'Discord için <25 MB sıkıştırılıyor...',
      toast_compressed_25: '<25 MB sıkıştırıldı ({size} MB) ve panoya kopyalandı',
      toast_compress_error: 'Sıkıştırma hatası: {err}',
      toast_exporting_audio: 'Seçili ses kanallarıyla dışa aktarılıyor...',
      toast_export_done: '{mode} dışa aktarıldı ({size} MB) ve panoya kopyalandı',
      toast_export_error: 'Dışa aktarma hatası: {err}',
      export_mode_lossless: 'Kayıpsız',
      export_mode_mix: 'Temiz Miks',
      toast_preparing_copy: 'Seçili ses kanalları hazırlanıp panoya kopyalanıyor...',
      toast_copy_selected_ok: 'Seçili ses kanallı video panoya kopyalandı (Ctrl+V)',
      toast_copy_error: 'Kopyalama hatası: {err}',
      toast_video_copied: 'Video panoya kopyalandı (Ctrl+V)',
      toast_snapshot_copied: 'Kare PNG olarak panoya kopyalandı (Ctrl+V)',
      toast_snapshot_taken: 'Kare yakalandı',
      toast_buffer_stopped: 'Tampon durduruldu',
      toast_buffer_started: 'Replay Buffer başlatıldı',
      toast_clip_saving: 'Klip belleğe alınıyor ve kaydediliyor...',
      toast_clip_saved: '{title} kaydedildi',
      toast_clip_failed: 'Klip kaydedilemedi (tampon hazır değil)',
      toast_mic_on: 'Mikrofon kaydı açıldı',
      toast_mic_off: 'Mikrofon kaydı kapatıldı',
      toast_theme_applied: 'Tema uygulandı: {name}',
      toast_ambient_applied: 'Ambiyans uygulandı: {name}',
      toast_setting_saved: 'Ayar kaydedildi',
      toast_lang_updated: 'Dil güncellendi',
      toast_hotkey_assigned: 'Kısayol tuşu başarıyla atandı',
      err_unknown: 'Bilinmeyen hata'
    },

    en: {
      // Window & Titlebar
      resize_horizontal: 'Resize Horizontally',
      resize_vertical: 'Resize Vertically',
      resize_corner: 'Resize Window',
      win_minimize: 'Minimize',
      win_minimize_aria: 'Minimize',
      win_maximize: 'Maximize / Restore',
      win_maximize_aria: 'Maximize',
      win_close: 'Close',

      // Sidebar
      nav_clips: 'My Clips',
      nav_player: 'Studio Player',
      nav_buffer: 'Capture & Buffer',
      nav_settings: 'Settings',
      sb_live_buffer: 'LIVE BUFFER',
      sb_wasapi_active: 'WASAPI Isolation Active',
      sb_standard_audio: 'Standard Audio Mode',
      sb_library_btn: 'Library',
      sb_library_title: 'Open Library Folder',
      sb_quick_settings_title: 'Quick Settings',

      // Tab 1: My Clips (Hero + Toolbar + Cards)
      hero_thumb_title: 'Open in Studio Player',
      hero_latest_badge: 'LATEST CLIP',
      hero_clips_unit: 'Clips',
      hero_ready_title: 'Clip Ready',
      hero_ready_meta: '1920x1080 • 60 FPS • Multi-Track Audio',
      hero_watch_trim: 'Play & Trim',
      hero_copy_discord: 'Copy to Discord',
      hero_latest_fallback: 'Latest Clip',
      track_3_separate: '3 Separate Audio Tracks',
      track_standard: 'Standard Audio',
      track_3_badge: '3 Tracks',
      track_sys_mic_badge: 'System + Mic',

      filter_all_games: 'All Games',
      filter_all: 'All',
      filter_15s: '15s',
      filter_30s: '30s',
      filter_60s_plus: '1m+',
      filter_favorites: 'Favorites',
      filter_trimmed: 'Trimmed',
      search_clips_placeholder: 'Search clips...',
      view_grid_title: 'Grid View',
      view_list_title: 'List View',
      empty_clips_title: 'No Clips Yet',
      empty_clips_desc_html: 'Press <strong style="color:var(--accent);">F8</strong> while playing to save an instant clip.',

      card_watch_title: 'Click to watch',
      card_fav_title: 'Toggle Favorite',
      card_copy_title: 'Copy to Clipboard (Ctrl+V)',
      card_rename_title: 'Rename',
      card_delete_title: 'Delete',

      // Tab 2: Studio Player
      player_default_game: 'Game',
      player_no_clip: 'No Clip Selected',
      player_rename_title: 'Rename Clip',
      player_rename_btn: 'Rename',
      trim_handle_in_title: 'Trim Start (Drag)',
      trim_handle_out_title: 'Trim End (Drag)',
      ctrl_play_title: 'Play / Pause (Space)',
      ctrl_back5_title: 'Back 5 Seconds',
      ctrl_fwd5_title: 'Forward 5 Seconds',
      ctrl_prevframe_title: 'Previous Frame (,)',
      ctrl_nextframe_title: 'Next Frame (.)',
      ctrl_mute_title: 'Mute / Unmute (M)',
      ctrl_volume_title: 'Volume',
      ctrl_ratio_title: 'Aspect Ratio',
      ratio_default: 'Default',
      ratio_fit_item: 'Default (Original)',
      ratio_16_9_item: '16:9 Widescreen',
      ratio_21_9_item: '21:9 Cinema',
      ratio_4_3_item: '4:3 Classic',
      ratio_fill_item: 'Fill Screen',
      ratio_fill_short: 'Fill',
      ctrl_speed_title: 'Playback Speed',
      speed_025_item: '0.25x Slow Motion',
      speed_100_item: '1.0x Normal',
      speed_200_item: '2.0x Fast',
      ctrl_snapshot_title: 'Capture Frame (PNG)',
      ctrl_fullscreen_title: 'Fullscreen (F)',

      // Live Audio Mixer
      mix_game: 'Game',
      mix_discord: 'Discord',
      mix_mic: 'Mic',
      mix_game_toggle_title: 'Toggle Game Audio',
      mix_discord_toggle_title: 'Toggle Discord Audio',
      mix_mic_toggle_title: 'Toggle Microphone Audio',
      mix_game_vol_title: 'Game Volume',
      mix_discord_vol_title: 'Discord Volume',
      mix_mic_vol_title: 'Mic Volume',
      mix_state_on: 'ON',
      mix_state_off: 'OFF',
      mix_summary_all_muted: 'Output Audio: All tracks muted (Silent Video)',
      mix_summary_active: 'Output Audio: {active}',
      mix_summary_partial: 'Output Audio: {active} ({muted} Muted)',

      // Right Panel: Trim & Export
      trim_card_title: 'Lossless Trim',
      unit_sec: 's',
      trim_in_label: 'Start (In)',
      trim_out_label: 'End (Out)',
      trim_set_in: '[I] Set Frame',
      trim_set_out: '[O] Set Frame',
      trim_btn_new: 'Trim & Save New Clip',
      trim_btn_trimming: 'Trimming...',
      trim_btn_overwrite: 'Overwrite Original',
      trim_btn_overwriting: 'Overwriting...',
      export_card_title: 'Discord & Export',
      export_selected_audio: 'Export Selected Audio',
      export_copy_clipboard: 'Copy to Clipboard (Ctrl+V)',

      // Tab 3: Capture & Buffer Center
      tampon_title: 'Capture & Buffer Center',
      tampon_desc: 'In-memory 2-second keyframe ring buffer, instant F8 capture, and hardware telemetry.',
      engine_error_default: 'Engine error',
      engine_error_status: 'ENGINE ERROR',
      buffer_active_status: 'REPLAY BUFFER ACTIVE',
      buffer_stopped_status: 'REPLAY BUFFER STOPPED',
      buffer_ready_sub: 'Last {sec}s Ready in RAM ({segs} segments • 0 Disk I/O)',
      buffer_paused_sub: 'Background recording paused',
      btn_stop_buffer: 'Stop Buffer',
      btn_start_buffer: 'Start Buffer',
      btn_capture_now: 'Capture Now',
      btn_saving: 'Saving...',
      default_clip_dur_label: 'Default Clip Duration',
      default_clip_dur_hint: 'Duration saved to disk when pressing the main clip hotkey ({key})',
      dur_15s: '15s',
      dur_30s: '30s',
      dur_45s: '45s',
      dur_60s: '1m (60s)',
      dur_120s: '2m (120s)',

      telemetry_title: 'Hardware & Audio Telemetry',
      telemetry_ram_label: 'RAM Buffer Usage',
      telemetry_game_label: 'Detected Game',
      telemetry_waiting_game: 'Waiting for active game',
      telemetry_pid_locked: 'Process Locked (PID {pid})',
      telemetry_enc_label: 'Encoder & Capture',
      telemetry_audio_label: 'WASAPI Process Loopback Isolation',
      status_idle: 'Idle',
      status_sleep_waiting: 'Waiting for Game (Sleep Mode)',

      // Tab 4: Settings
      settings_title: 'System Settings',
      settings_desc: 'Ecosystem themes, language preference, hotkeys, process-locked audio isolation, and GPU encoder.',
      settings_tab_appearance: 'Appearance & General',
      settings_tab_audio: 'Audio & Mic',
      settings_tab_encoder: 'Encoder & Capture',
      settings_tab_hotkeys: 'Hotkeys',
      settings_tab_storage: 'Storage & Quota',

      // Settings: Language
      settings_lang_title: 'Interface Language',
      settings_lang_desc: 'Auto mode follows the shared Revs Ecosystem preference or Windows display language.',
      lang_auto: 'Auto',

      // Settings: Themes & Ambient
      settings_theme_title: 'Interface Theme',
      settings_theme_desc: 'Selected theme applies instantly to titlebar, studio dock, and startup frame.',
      theme_purple: 'Neon Purple',
      theme_cyan: 'Cyber Cyan',
      theme_oled: 'OLED Black',
      theme_emerald: 'Emerald Green',
      theme_crimson: 'Ruby Crimson',
      theme_sakura: 'Sakura Pink',
      theme_blue: 'Ocean Blue',
      theme_amber: 'Sunset Amber',

      settings_ambient_title: 'Background Ambience',
      settings_ambient_desc: 'Choose background texture and lighting effect.',
      bg_aurora_title: 'Cyber Aurora',
      bg_aurora_sub: 'Color Glow Halo',
      bg_grid_title: 'Cyber Grid',
      bg_grid_sub: 'Geometric Texture',
      bg_hologram_title: 'Hologram Wave',
      bg_hologram_sub: 'Rotating Watermark',
      bg_none_title: 'Minimal / Matte',
      bg_none_sub: 'Solid Background',

      // Settings: Audio
      settings_audio_title: 'Multi-Track Audio & Process Isolation',
      settings_game_audio_source: 'Game Audio Source',
      audio_src_active_game: 'Active Game Only (Recommended)',
      audio_src_all_except_discord: 'All System (Exclude Discord)',
      settings_mic_device: 'Microphone Input Device',
      mic_auto_detect: 'Auto Detect (Recommended)',
      settings_audio_cue_label: 'Play subtle audio confirmation cue when a clip is saved',
      settings_test_cue_btn: 'Test Sound',

      // Settings: Encoder
      settings_encoder_title: 'Hardware Encoder & 4:3 Stretched',
      settings_encoder_desc: 'Pick GPU encoding profile and zero-black-bar CS2 4:3 stretch mode.',
      settings_gpu_encoder: 'Video Encoder (GPU)',
      seg_auto: 'Auto',
      settings_resolution: 'Recording Resolution',
      seg_native: 'Native',
      settings_aspect_ratio: 'Aspect Ratio (CS2 4:3)',
      seg_stretch_16_9: '4:3 → 16:9 Stretch',
      seg_original_ratio: 'Original Ratio',
      settings_target_fps: 'Target FPS',
      settings_bitrate: 'Bitrate',
      settings_only_in_game: 'Only run buffer while a game is open (Sleep on desktop)',

      // Settings: Hotkeys
      settings_hotkeys_title: 'Global In-Game Hotkeys',
      settings_hotkeys_desc: 'Instant (<20 ms) response in fullscreen games via 64-bit Win32 hook. Click any card to rebind.',
      hk_clip_default_title: 'Main Clip Hotkey',
      hk_clip_default_desc: 'Saves an instant clip using default duration',
      hk_clip_default_modal: 'Main Clip Hotkey (Default)',
      hk_clip_15s_title: '15-Second Clip',
      hk_clip_15s_desc: 'Saves the last 15 seconds directly',
      hk_clip_15s_modal: '15-Second Clip Hotkey',
      hk_clip_30s_title: '30-Second Clip',
      hk_clip_30s_desc: 'Saves the last 30 seconds directly',
      hk_clip_30s_modal: '30-Second Clip Hotkey',
      hk_clip_60s_title: '1-Minute Clip',
      hk_clip_60s_desc: 'Saves the last 1 minute directly',
      hk_clip_60s_modal: '1-Minute Clip Hotkey',
      hk_screenshot_title: 'Screenshot (PNG)',
      hk_screenshot_desc: 'Captures instantly and copies to clipboard',
      hk_screenshot_modal: 'Screenshot Hotkey',
      hk_mic_toggle_title: 'Toggle Microphone',
      hk_mic_toggle_desc: 'Instantly mutes or unmutes mic track',
      hk_mic_toggle_modal: 'Toggle Microphone Hotkey',

      // Settings: Storage
      settings_storage_title: 'Smart Disk Quota (Storage Guard)',
      settings_storage_desc: 'Automatically cleans oldest non-favorite clips when quota is exceeded.',
      settings_max_quota: 'Maximum Disk Quota',
      seg_unlimited: 'Unlimited',
      settings_library_path: 'Library Location',
      settings_open_folder: 'Open Folder',

      // Bottom Studio Dock Bar
      dock_toggle_title: 'Start / Stop Buffer',
      dock_start: 'Start',
      dock_stop: 'Stop',
      dock_clip_btn: 'Clip',
      dock_ch_game_title: 'Game Audio Channel',
      dock_ch_game: 'Game',
      dock_ch_discord_title: 'Discord Audio Channel',
      dock_ch_discord: 'Discord',
      dock_ch_mic_title: 'Toggle Microphone Instantly',
      dock_ch_mic: 'Mic',
      dock_aspect_original: 'Original',

      // Modals
      modal_key_title: 'Press New Key',
      modal_key_assign: 'Assign New Key',
      modal_key_desc: 'Press any keyboard key (F8, Alt+M, Space) or side mouse button (Mouse 4 / 5).',
      modal_listening: 'Listening...',
      modal_cancel: 'Cancel',
      modal_confirm: 'Confirm',
      modal_save: 'Save',
      modal_confirm_title: 'Confirm Action',
      modal_confirm_desc: 'Are you sure you want to perform this action?',
      modal_rename_title: 'Rename Clip',
      modal_rename_desc: 'Enter a new title for this clip:',
      modal_rename_placeholder: 'e.g. CS2 1v4 Clutch',
      modal_delete_title: 'Delete Clip',
      modal_delete_desc: 'Are you sure you want to permanently delete \'{title}\'?',
      modal_delete_ok: 'Delete',
      modal_overwrite_title: 'Confirm Overwrite',
      modal_overwrite_desc: 'Overwrite the original clip with the trimmed version? This cannot be undone.',
      modal_overwrite_ok: 'Overwrite',

      // Toasts & Dynamic Feedback
      toast_hero_copied: 'Latest clip copied to clipboard (Ctrl+V)',
      toast_fav_added: 'Added to favorites',
      toast_fav_removed: 'Removed from favorites',
      toast_clip_copied: 'Clip copied to clipboard (Ctrl+V)',
      toast_renamed: 'Renamed to: {title}',
      toast_clip_deleted: 'Clip deleted',
      toast_trim_saved: 'Clip trimmed with selected audio tracks and added to library',
      toast_trim_error: 'Trim error: {err}',
      toast_trim_overwritten: 'Original clip trimmed and updated',
      toast_compressing_10: 'Compressing <10 MB for Discord...',
      toast_compressed_10: 'Compressed <10 MB ({size} MB) and copied to clipboard',
      toast_compressing_25: 'Compressing <25 MB for Discord...',
      toast_compressed_25: 'Compressed <25 MB ({size} MB) and copied to clipboard',
      toast_compress_error: 'Compression error: {err}',
      toast_exporting_audio: 'Exporting with selected audio tracks...',
      toast_export_done: '{mode} exported ({size} MB) and copied to clipboard',
      toast_export_error: 'Export error: {err}',
      export_mode_lossless: 'Lossless',
      export_mode_mix: 'Clean Mix',
      toast_preparing_copy: 'Preparing selected audio tracks for clipboard...',
      toast_copy_selected_ok: 'Video with selected audio copied to clipboard (Ctrl+V)',
      toast_copy_error: 'Copy error: {err}',
      toast_video_copied: 'Video copied to clipboard (Ctrl+V)',
      toast_snapshot_copied: 'Frame copied as PNG to clipboard (Ctrl+V)',
      toast_snapshot_taken: 'Frame captured',
      toast_buffer_stopped: 'Buffer stopped',
      toast_buffer_started: 'Replay Buffer started',
      toast_clip_saving: 'Capturing buffer and saving clip...',
      toast_clip_saved: '{title} saved',
      toast_clip_failed: 'Failed to save clip (buffer not ready)',
      toast_mic_on: 'Microphone recording enabled',
      toast_mic_off: 'Microphone recording muted',
      toast_theme_applied: 'Theme applied: {name}',
      toast_ambient_applied: 'Ambience applied: {name}',
      toast_setting_saved: 'Setting saved',
      toast_lang_updated: 'Language updated',
      toast_hotkey_assigned: 'Hotkey assigned successfully',
      err_unknown: 'Unknown error'
    }
  };

  let currentPref = 'auto';
  let currentLang = 'en';

  function resolveLang(pref) {
    const p = String(pref || 'auto').trim().toLowerCase();
    if (p === 'tr' || p === 'en') return p;
    const boot = (typeof window !== 'undefined' && window.__REVS_BOOT__) || null;
    if (boot && (boot.effective_language === 'tr' || boot.effective_language === 'en')) {
      return boot.effective_language;
    }
    if (typeof document !== 'undefined' && document.documentElement) {
      const htmlLang = (document.documentElement.getAttribute('lang') || '').trim().toLowerCase();
      if (htmlLang === 'tr' || htmlLang === 'en') return htmlLang;
    }
    if (typeof navigator !== 'undefined' && navigator.language) {
      return navigator.language.toLowerCase().startsWith('tr') ? 'tr' : 'en';
    }
    return 'en';
  }

  function initFromBoot() {
    const boot = (typeof window !== 'undefined' && window.__REVS_BOOT__) || null;
    if (boot) {
      currentPref = String(boot.language || boot.config?.language || 'auto').trim().toLowerCase();
      currentLang = (boot.effective_language === 'tr' || boot.effective_language === 'en')
        ? boot.effective_language
        : resolveLang(currentPref);
    } else {
      currentPref = 'auto';
      currentLang = resolveLang('auto');
    }
    if (typeof document !== 'undefined' && document.documentElement) {
      document.documentElement.setAttribute('lang', currentLang);
    }
  }

  function t(key, params) {
    const table = DICT[currentLang] || DICT.en;
    let str = Object.prototype.hasOwnProperty.call(table, key)
      ? table[key]
      : (Object.prototype.hasOwnProperty.call(DICT.en, key) ? DICT.en[key] : key);
    if (params && typeof params === 'object') {
      Object.keys(params).forEach(k => {
        str = str.replace(new RegExp(`\\{${k}\\}`, 'g'), String(params[k]));
      });
    }
    return str;
  }

  function applyTranslations(root) {
    if (typeof document === 'undefined') return;
    const scope = root || document;

    scope.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      if (key) el.textContent = t(key);
    });
    scope.querySelectorAll('[data-i18n-html]').forEach(el => {
      const key = el.getAttribute('data-i18n-html');
      if (key) el.innerHTML = t(key);
    });
    scope.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
      const key = el.getAttribute('data-i18n-placeholder');
      if (key) el.setAttribute('placeholder', t(key));
    });
    scope.querySelectorAll('[data-i18n-title]').forEach(el => {
      const key = el.getAttribute('data-i18n-title');
      if (key) el.setAttribute('title', t(key));
    });
    scope.querySelectorAll('[data-i18n-aria]').forEach(el => {
      const key = el.getAttribute('data-i18n-aria');
      if (key) el.setAttribute('aria-label', t(key));
    });

    const badge = document.getElementById('lang-effective-badge');
    if (badge) badge.textContent = currentLang.toUpperCase();
  }

  function getLang() {
    return currentLang;
  }

  function getPref() {
    return currentPref;
  }

  function setLang(langOrPref, effectiveOverride) {
    const p = String(langOrPref || 'auto').trim().toLowerCase();
    currentPref = (p === 'tr' || p === 'en' || p === 'auto') ? p : 'auto';
    if (effectiveOverride === 'tr' || effectiveOverride === 'en') {
      currentLang = effectiveOverride;
    } else {
      currentLang = resolveLang(currentPref);
    }
    if (typeof document !== 'undefined' && document.documentElement) {
      document.documentElement.setAttribute('lang', currentLang);
    }
    applyTranslations();
    if (typeof window !== 'undefined' && typeof window.dispatchEvent === 'function') {
      window.dispatchEvent(new CustomEvent('revs:langchange', {
        detail: { lang: currentLang, pref: currentPref }
      }));
    }
    return currentLang;
  }

  initFromBoot();

  if (typeof window !== 'undefined') {
    window.RevsI18n = {
      t,
      applyTranslations,
      getLang,
      getPref,
      setLang,
      resolveLang,
      DICT
    };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { t, applyTranslations, getLang, getPref, setLang, resolveLang, DICT };
  }
})();
