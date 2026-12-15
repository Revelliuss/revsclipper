/* ==========================================================================
   REVS CLIPPER STUDIO v1.0 MASTER EDITION — JAVASCRIPT APP LOGIC
   Revs Media Studio v5.0 & Novel v0.9 UX Layer:
   Bottom Studio Dock, Hero Showcase, Draggable Trim Handles, Custom Faders,
   Segmented Settings, Live 3-Track Mixer, SSR Boot, 0 Native Popups
   ========================================================================== */

(function () {
  'use strict';

  let _booted = false;

  const t = (key, params) => (
    (window.RevsI18n && typeof window.RevsI18n.t === 'function')
      ? window.RevsI18n.t(key, params)
      : key
  );

  const SVG_ICONS = {
    play: '<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>',
    playLg: '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>',
    copy: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
    edit: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>',
    trash: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>',
    star: '<svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>',
    check: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    warn: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    info: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>',
    stop: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>',
    bolt: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>'
  };

  const state = {
    theme: document.documentElement.getAttribute('data-theme') || 'purple',
    bgStyle: document.documentElement.getAttribute('data-bg-style') || 'aurora',
    clips: [],
    activeClip: null,
    activeTab: 'tab-klipler',
    isRecordingKey: false,
    recordingTarget: null,
    selectedDuration: 30,
    config: {},
    bufferStatus: {
      is_running: true,
      status: 'starting',
      last_error: null,
      buffered_seconds: 0,
      max_buffer_seconds: 120,
      buffer_mb: 0,
      current_game: 'Genel_Oyun',
      current_game_pid: null,
      audio_mode: 'multitrack',
      audio_mode_label: '',
      process_loopback_ok: true,
      discord_detected: false,
      capture_backend: 'wgc',
      encoder: 'nvenc'
    },
    filterGame: 'all',
    filterDuration: 'all',
    searchQuery: '',
    trimIn: 0,
    trimOut: 0,
    uiPlaybackNotified: false,
    mixer: {
      isMultitrack: false,
      usingSeparateTracks: false,
      tracksLoadedForClipId: null,
      game: { enabled: true, volume: 100 },
      discord: { enabled: true, volume: 100 },
      mic: { enabled: true, volume: 100 }
    }
  };

  // ---------------------------------------------------------------------------
  // 1. API ADAPTER (PRESERVES ALL AppApi & /api/* CONTRACTS 100%)
  // ---------------------------------------------------------------------------
  const Api = {
    call: async function (method, ...args) {
      if (window.pywebview && window.pywebview.api && typeof window.pywebview.api[method] === 'function') {
        try {
          return await window.pywebview.api[method](...args);
        } catch (e) {
          console.error(`PyWebView API call error [${method}]:`, e);
        }
      }

      try {
        const restMap = {
          'get_status': { url: '/api/status', method: 'GET' },
          'get_clips': { url: '/api/clips', method: 'GET' },
          'get_config': { url: '/api/config', method: 'GET' },
          'get_audio_devices': { url: '/api/audio_devices', method: 'GET' },
          'save_config': { url: '/api/config', method: 'POST', body: args[0] },
          'start_buffer': { url: '/api/start_buffer', method: 'POST' },
          'stop_buffer': { url: '/api/stop_buffer', method: 'POST' },
          'trigger_clip': { url: '/api/trigger_clip', method: 'POST', body: { duration: args[0], wait_for_finish: args[1] !== undefined ? args[1] : true } },
          'set_ui_playback_active': { url: '/api/ui_playback', method: 'POST', body: { active: Boolean(args[0]) } },
          'take_screenshot': { url: '/api/screenshot', method: 'POST' },
          'rename_clip': { url: '/api/rename_clip', method: 'POST', body: { clip_id: args[0], title: args[1] } },
          'trim_clip': {
            url: '/api/trim',
            method: 'POST',
            body: {
              clip_id: args[0],
              start: args[1],
              end: args[2],
              overwrite: args[3],
              mute_mic: args[4],
              include_game: args[5] !== undefined ? args[5] : true,
              include_discord: args[6] !== undefined ? args[6] : true,
              include_mic: args[7] !== undefined ? args[7] : true
            }
          },
          'compress_clip': {
            url: '/api/compress',
            method: 'POST',
            body: {
              clip_id: args[0],
              target_mb: args[1],
              include_game: args[2] !== undefined ? args[2] : true,
              include_discord: args[3] !== undefined ? args[3] : true,
              include_mic: args[4] !== undefined ? args[4] : true
            }
          },
          'export_with_audio_mix': {
            url: '/api/export_audio_mix',
            method: 'POST',
            body: {
              clip_id: args[0],
              include_game: args[1] !== undefined ? args[1] : true,
              include_discord: args[2] !== undefined ? args[2] : true,
              include_mic: args[3] !== undefined ? args[3] : true,
              copy_clipboard: args[4] !== undefined ? args[4] : true
            }
          },
          'toggle_favorite': { url: '/api/toggle_favorite', method: 'POST', body: { clip_id: args[0] } },
          'delete_clip': { url: '/api/delete_clip', method: 'POST', body: { clip_id: args[0] } },
          'copy_to_clipboard': { url: '/api/copy_clipboard', method: 'POST', body: { clip_id: args[0] } }
        };

        const target = restMap[method];
        if (target) {
          const opts = {
            method: target.method,
            headers: { 'Content-Type': 'application/json' }
          };
          if (target.body !== undefined) opts.body = JSON.stringify(target.body);
          const res = await fetch(target.url, opts);
          return await res.json();
        }
      } catch (err) {
        console.warn(`REST fallback failed for [${method}]:`, err);
      }
      return null;
    }
  };

  function notifyUiPlayback(active) {
    const flag = Boolean(active);
    if (state.uiPlaybackNotified === flag) return;
    state.uiPlaybackNotified = flag;
    Api.call('set_ui_playback_active', flag);
  }

  function syncFaderTrack(el) {
    if (!el) return;
    const min = parseFloat(el.min || 0);
    const max = parseFloat(el.max || 100);
    const val = parseFloat(el.value || 0);
    const pct = max > min ? ((val - min) / (max - min)) * 100 : 0;
    el.style.setProperty('--fader-pct', `${Math.max(0, Math.min(100, pct))}%`);
  }

  function syncAllFaders() {
    document.querySelectorAll('.studio-fader').forEach(syncFaderTrack);
  }

  // ---------------------------------------------------------------------------
  // 2. THEME & LOGO SWITCHER
  // ---------------------------------------------------------------------------
  window.applyThemeLogos = function (themeId) {
    const currentTheme = themeId || document.documentElement.getAttribute('data-theme') || 'purple';
    const themeLogo = `app_icon_${currentTheme}.png`;

    document.querySelectorAll('.brand-logo, .custom-titlebar-icon').forEach(img => {
      if (img.getAttribute('src') !== themeLogo) {
        img.src = themeLogo;
      }
      img.onerror = () => { img.src = 'app_icon.png'; };
    });
  };

  function applyTheme(themeId, persist = false) {
    state.theme = themeId;
    document.documentElement.setAttribute('data-theme', themeId);
    window.applyThemeLogos(themeId);

    document.querySelectorAll('.theme-card').forEach(card => {
      card.classList.toggle('active', card.getAttribute('data-theme-id') === themeId);
    });

    if (persist) {
      state.config.theme = themeId;
      Api.call('save_config', state.config);
    }
  }

  function applyBgStyle(bgStyle) {
    state.bgStyle = bgStyle;
    document.documentElement.setAttribute('data-bg-style', bgStyle);

    document.querySelectorAll('.bg-style-card').forEach(card => {
      card.classList.toggle('active', card.getAttribute('data-bg-style-id') === bgStyle);
    });
  }

  // ---------------------------------------------------------------------------
  // 3. SINGLE-BOOT INITIALIZATION (SSR HYDRATION + _booted GUARD)
  // ---------------------------------------------------------------------------
  function refreshDynamicTranslations() {
    updateGameFilterOptions();
    updateHeroShowcase();
    renderClipsGrid();
    updateMixerUI();
    updateTrimUI();
    updateDockCodecBadge();
    updateDefaultDurHint();
    applyStatusToUI(state.bufferStatus);

    const activeRatioBtn = document.querySelector('#menu-ratio-popover .popover-item.active');
    const lblRatio = document.getElementById('current-ratio-label');
    if (lblRatio && activeRatioBtn) {
      const r = activeRatioBtn.getAttribute('data-ratio');
      if (r === 'fit') lblRatio.textContent = t('ratio_default');
      else if (r === 'fill') lblRatio.textContent = t('ratio_fill_short');
      else lblRatio.textContent = activeRatioBtn.textContent.split(' ')[0];
    }

    const audioAutoOpt = document.querySelector('#setting-audio-device option[value="auto"]');
    if (audioAutoOpt) audioAutoOpt.textContent = t('mic_auto_detect');

    const mixerBadge = document.getElementById('mixer-mode-badge');
    if (mixerBadge && state.activeClip) {
      mixerBadge.textContent = state.activeClip.has_separate_discord ? t('track_3_badge') : t('track_sys_mic_badge');
    }
  }

  function updateDefaultDurHint() {
    const hint = document.getElementById('default-clip-dur-hint');
    if (hint) {
      const hk = state.config.hotkey_clip_default || 'F8';
      hint.textContent = t('default_clip_dur_hint', { key: hk });
    }
  }

  function bootApp() {
    if (_booted) return;
    _booted = true;

    if (window.RevsI18n) {
      window.RevsI18n.applyTranslations();
    }
    window.addEventListener('revs:langchange', () => {
      refreshDynamicTranslations();
    });

    initTitlebar();
    initNavigation();
    initHeroShowcase();
    initGalleryFilters();
    initStudioPlayer();
    initAudioMixerControls();
    initTamponCenter();
    initStudioDock();
    initHotkeysAndAudio();
    initSettingsAndThemes();
    initModals();

    document.querySelectorAll('.studio-fader').forEach(el => {
      syncFaderTrack(el);
      el.addEventListener('input', () => syncFaderTrack(el));
    });

    if (window.__REVS_BOOT__) {
      const boot = window.__REVS_BOOT__;
      if (window.RevsI18n && (boot.effective_language || boot.language)) {
        window.RevsI18n.setLang(
          boot.language || boot.config?.language || 'auto',
          boot.effective_language
        );
      }
      if (boot.config) {
        state.config = Object.assign({}, boot.config);
        applyConfigToUI(state.config);
      }
      if (Array.isArray(boot.clips)) {
        state.clips = boot.clips;
        updateGameFilterOptions();
        renderClipsGrid();
        updateHeroShowcase();
        updateQuickStatsCards();
      }
      if (boot.status) {
        applyStatusToUI(boot.status);
      }
      if (boot.library_dir) {
        const libInput = document.getElementById('setting-library-path');
        if (libInput) libInput.value = boot.library_dir;
      }
    } else {
      refreshAllData();
    }

    updateDefaultDurHint();
    syncAllFaders();
    setInterval(pollDiagnostics, 1500);
  }

  document.addEventListener('DOMContentLoaded', bootApp);

  // ---------------------------------------------------------------------------
  // 4. TITLEBAR & FRAMELESS RESIZE
  // ---------------------------------------------------------------------------
  function initTitlebar() {
    const btnMin = document.getElementById('win-btn-min');
    const btnMax = document.getElementById('win-btn-max');
    const btnClose = document.getElementById('win-btn-close');

    if (btnMin) btnMin.addEventListener('click', () => Api.call('minimize'));
    if (btnMax) btnMax.addEventListener('click', () => Api.call('toggle_maximize'));
    if (btnClose) btnClose.addEventListener('click', () => Api.call('close_app'));

    const resizeDirMap = {
      'r': 'e', 'b': 's', 'l': 'w', 't': 'n',
      'br': 'se', 'bl': 'sw', 'tr': 'ne', 'tl': 'nw'
    };

    document.querySelectorAll('.win-resize-handle').forEach(handle => {
      handle.addEventListener('mousedown', () => {
        const r = handle.getAttribute('data-resize');
        Api.call('start_resize', resizeDirMap[r] || r);
      });
    });
  }

  // ---------------------------------------------------------------------------
  // 5. NAVIGATION & TABS
  // ---------------------------------------------------------------------------
  function initNavigation() {
    document.querySelectorAll('.nav-item').forEach(item => {
      item.addEventListener('click', () => {
        switchTab(item.getAttribute('data-tab'));
      });
    });

    const btnOpenFolder = document.getElementById('btn-open-clips-folder');
    if (btnOpenFolder) {
      btnOpenFolder.addEventListener('click', () => Api.call('open_folder', 'clips'));
    }

    const btnGear = document.getElementById('btn-open-settings');
    if (btnGear) {
      btnGear.addEventListener('click', () => switchTab('tab-ayarlar'));
    }
  }

  function switchTab(tabId) {
    state.activeTab = tabId;
    document.querySelectorAll('.nav-item').forEach(b => {
      b.classList.toggle('active', b.getAttribute('data-tab') === tabId);
    });
    document.querySelectorAll('.tab-section').forEach(sec => {
      sec.classList.toggle('active', sec.id === tabId);
    });

    if (tabId !== 'tab-oynatici') {
      const video = document.getElementById('studio-video');
      if (video && !video.paused) video.pause();
      pauseAllSeparateAudio();
      notifyUiPlayback(false);
    }

    if (tabId === 'tab-klipler') {
      refreshClipsList();
    } else if (tabId === 'tab-oynatici') {
      if (!state.activeClip && state.clips.length > 0) {
        loadClipIntoPlayer(state.clips[0]);
      }
    }
  }

  // ---------------------------------------------------------------------------
  // 6. HERO SHOWCASE & CINEMATIC CLIPS GALLERY
  // ---------------------------------------------------------------------------
  function initHeroShowcase() {
    const openLatest = () => {
      if (!state.clips.length) return;
      loadClipIntoPlayer(state.clips[0]);
      switchTab('tab-oynatici');
    };

    const btnWatch = document.getElementById('btn-hero-watch');
    const thumbTrigger = document.getElementById('hero-thumb-trigger');
    const btnCopy = document.getElementById('btn-hero-copy');

    if (btnWatch) btnWatch.addEventListener('click', openLatest);
    if (thumbTrigger) thumbTrigger.addEventListener('click', openLatest);

    if (btnCopy) {
      btnCopy.addEventListener('click', async () => {
        if (!state.clips.length) return;
        const latest = state.clips[0];
        const ok = await Api.call('copy_to_clipboard', latest.id);
        if (ok && ok.success !== false) {
          showToast(t('toast_hero_copied'), 'success');
        }
      });
    }
  }

  function updateHeroShowcase() {
    const hero = document.getElementById('latest-clip-hero');
    if (!hero) return;

    if (!state.clips.length) {
      hero.style.display = 'none';
      return;
    }

    const latest = state.clips[0];
    hero.style.display = 'block';

    const thumbUrl = `/thumb/${encodeURIComponent(latest.id)}`;
    const bgImg = document.getElementById('hero-backdrop-img');
    const thumbImg = document.getElementById('hero-thumb-img');
    const durEl = document.getElementById('hero-clip-dur');
    const gameEl = document.getElementById('hero-clip-game');
    const titleEl = document.getElementById('hero-clip-title');
    const metaEl = document.getElementById('hero-clip-meta');

    if (bgImg) bgImg.src = thumbUrl;
    if (thumbImg) thumbImg.src = thumbUrl;
    if (durEl) durEl.innerText = formatDuration(latest.duration);
    if (gameEl) gameEl.innerText = latest.game || 'Genel_Oyun';
    if (titleEl) titleEl.innerText = latest.title || t('hero_latest_fallback');

    const tracks = Array.isArray(latest.audio_tracks) ? latest.audio_tracks : [];
    const trackLabel = tracks.length >= 4 ? t('track_3_separate') : t('track_standard');
    if (metaEl) {
      metaEl.innerText = `${latest.resolution || '1920x1080'} • ${latest.fps || 60} FPS • ${latest.size_mb || 0} MB • ${trackLabel}`;
    }
  }

  function initGalleryFilters() {
    const gameSelect = document.getElementById('filter-game-select');
    if (gameSelect) {
      gameSelect.addEventListener('change', (e) => {
        state.filterGame = e.target.value;
        renderClipsGrid();
      });
    }

    const pills = document.querySelectorAll('#filter-duration-pills .filter-pill');
    pills.forEach(p => {
      p.addEventListener('click', () => {
        pills.forEach(x => x.classList.remove('active'));
        p.classList.add('active');
        state.filterDuration = p.getAttribute('data-filter');
        renderClipsGrid();
      });
    });

    const searchInput = document.getElementById('search-clips-input');
    if (searchInput) {
      searchInput.addEventListener('input', (e) => {
        state.searchQuery = e.target.value.toLowerCase().trim();
        renderClipsGrid();
      });
    }

    const btnGrid = document.getElementById('btn-view-grid');
    const btnList = document.getElementById('btn-view-list');
    const container = document.getElementById('clips-list-container');

    if (btnGrid && btnList && container) {
      btnGrid.addEventListener('click', () => {
        container.className = 'clips-grid';
        btnGrid.classList.add('active-view-btn');
        btnList.classList.remove('active-view-btn');
      });
      btnList.addEventListener('click', () => {
        container.className = 'clips-grid list-view';
        btnList.classList.add('active-view-btn');
        btnGrid.classList.remove('active-view-btn');
      });
    }
  }

  async function refreshClipsList() {
    const clips = await Api.call('get_clips');
    if (Array.isArray(clips)) {
      state.clips = clips;
      updateGameFilterOptions();
      updateHeroShowcase();
      renderClipsGrid();
      updateQuickStatsCards();
    }
  }

  function updateGameFilterOptions() {
    const select = document.getElementById('filter-game-select');
    if (!select) return;

    const games = Array.from(new Set(state.clips.map(c => c.game || 'Genel_Oyun')));
    let html = `<option value="all">${escapeHtml(t('filter_all_games'))}</option>`;
    games.forEach(g => {
      html += `<option value="${escapeHtml(g)}">${escapeHtml(g)}</option>`;
    });
    select.innerHTML = html;
    select.value = state.filterGame;
  }

  function updateQuickStatsCards() {
    const totalCount = state.clips.length;
    const totalMb = state.clips.reduce((acc, c) => acc + (parseFloat(c.size_mb) || 0), 0);
    const sizeText = totalMb >= 1024 ? `${(totalMb / 1024).toFixed(1)} GB` : `${Math.round(totalMb)} MB`;

    const elTotal = document.getElementById('stat-total-clips');
    const elStorage = document.getElementById('stat-total-storage');
    const navBadge = document.getElementById('nav-clips-count');

    if (elTotal) elTotal.innerText = totalCount;
    if (elStorage) elStorage.innerText = sizeText;
    if (navBadge) navBadge.innerText = totalCount;
  }

  function formatShortDate(ts) {
    if (!ts) return '';
    try {
      const d = new Date(ts * 1000);
      return `${d.getDate().toString().padStart(2, '0')}.${(d.getMonth() + 1).toString().padStart(2, '0')}`;
    } catch (_) {
      return '';
    }
  }

  function renderClipsGrid() {
    const container = document.getElementById('clips-list-container');
    const emptyState = document.getElementById('clips-empty-state');
    if (!container) return;

    const filtered = state.clips.filter(c => {
      if (state.filterGame !== 'all' && c.game !== state.filterGame) return false;
      if (state.filterDuration === '15s' && (c.duration < 10 || c.duration > 20)) return false;
      if (state.filterDuration === '30s' && (c.duration < 21 || c.duration > 40)) return false;
      if (state.filterDuration === '60s' && c.duration < 45) return false;
      if (state.filterDuration === 'favorite' && !c.favorite) return false;
      if (state.filterDuration === 'trimmed' && !c.is_trimmed) return false;

      if (state.searchQuery) {
        const titleMatch = (c.title || '').toLowerCase().includes(state.searchQuery);
        const gameMatch = (c.game || '').toLowerCase().includes(state.searchQuery);
        if (!titleMatch && !gameMatch) return false;
      }
      return true;
    });

    if (filtered.length === 0) {
      container.innerHTML = '';
      if (emptyState) emptyState.style.display = 'block';
      return;
    }

    if (emptyState) emptyState.style.display = 'none';

    let html = '';
    filtered.forEach(clip => {
      const isFav = clip.favorite ? 'active' : '';
      const formattedDur = formatDuration(clip.duration);
      const thumbUrl = `/thumb/${encodeURIComponent(clip.id)}`;
      const tracks = Array.isArray(clip.audio_tracks) ? clip.audio_tracks : [];
      const multiBadge = tracks.length >= 4 ? `<span class="badge-tracks">${escapeHtml(t('track_3_badge'))}</span>` : '';
      const dateStr = formatShortDate(clip.created_at);
      const metaParts = [dateStr, clip.resolution || '1080p', `${clip.size_mb || 0} MB`].filter(Boolean).join(' • ');

      html += `
        <div class="clip-item" data-id="${escapeHtml(clip.id)}" data-action="watch">
          <div class="clip-media" data-action="watch" title="${escapeHtml(t('card_watch_title'))}">
            <img src="${thumbUrl}" alt="Thumbnail" onerror="this.src='app_icon.png'">
            <video class="clip-hover-video" preload="none" muted loop playsinline></video>
            <div class="clip-center-play">${SVG_ICONS.playLg}</div>
            <span class="badge-tag">${escapeHtml(clip.game || 'Genel_Oyun')}</span>
            ${multiBadge}
            <span class="badge-dur">${formattedDur}</span>
            <button class="btn-fav-star ${isFav}" type="button" data-action="toggle-fav" title="${escapeHtml(t('card_fav_title'))}">${SVG_ICONS.star}</button>
          </div>
          <div class="clip-details">
            <div class="clip-text-col">
              <div class="clip-heading" title="${escapeHtml(clip.title)}">${escapeHtml(clip.title)}</div>
              <div class="clip-sub">${escapeHtml(metaParts)}</div>
            </div>
            <div class="clip-icon-actions">
              <button class="btn-act" type="button" data-action="copy-clip" title="${escapeHtml(t('card_copy_title'))}">${SVG_ICONS.copy}</button>
              <button class="btn-act" type="button" data-action="rename" title="${escapeHtml(t('card_rename_title'))}">${SVG_ICONS.edit}</button>
              <button class="btn-act danger-hover" type="button" data-action="delete" title="${escapeHtml(t('card_delete_title'))}">${SVG_ICONS.trash}</button>
            </div>
          </div>
        </div>
      `;
    });

    container.innerHTML = html;

    container.querySelectorAll('.clip-item').forEach(card => {
      const clipId = card.getAttribute('data-id');
      const clip = state.clips.find(c => c.id === clipId);
      if (!clip) return;

      const mediaBox = card.querySelector('.clip-media');
      const hoverVideo = card.querySelector('.clip-hover-video');

      if (mediaBox && hoverVideo) {
        mediaBox.addEventListener('mouseenter', () => {
          if (!hoverVideo.src) {
            hoverVideo.src = `/stream/${encodeURIComponent(clipId)}`;
          }
          hoverVideo.currentTime = 0;
          hoverVideo.play().catch(() => {});
        });
        mediaBox.addEventListener('mouseleave', () => {
          hoverVideo.pause();
        });
      }

      card.addEventListener('click', (e) => {
        if (e.target.closest('button')) return;
        loadClipIntoPlayer(clip);
        switchTab('tab-oynatici');
      });

      card.querySelectorAll('button[data-action]').forEach(btn => {
        btn.addEventListener('click', async (e) => {
          e.stopPropagation();
          const action = btn.getAttribute('data-action');

          if (action === 'toggle-fav') {
            btn.classList.remove('popping');
            void btn.offsetWidth;
            btn.classList.add('popping');
            const res = await Api.call('toggle_favorite', clipId);
            if (res && res.success) {
              clip.favorite = res.favorite;
              btn.classList.toggle('active', clip.favorite);
              showToast(clip.favorite ? t('toast_fav_added') : t('toast_fav_removed'), 'info');
            }
          } else if (action === 'copy-clip') {
            const ok = await Api.call('copy_to_clipboard', clipId);
            if (ok && ok.success !== false) {
              showToast(t('toast_clip_copied'), 'success');
            }
          } else if (action === 'rename') {
            const newTitle = await showRenameModal(clip.title);
            if (newTitle && newTitle !== clip.title) {
              const res = await Api.call('rename_clip', clipId, newTitle);
              if (res && res.success) {
                clip.title = newTitle;
                showToast(t('toast_renamed', { title: newTitle }), 'success');
                refreshClipsList();
                if (state.activeClip && state.activeClip.id === clipId) {
                  const titleEl = document.getElementById('player-clip-title');
                  if (titleEl) titleEl.textContent = newTitle;
                }
              }
            }
          } else if (action === 'delete') {
            const ok = await showConfirmModal({
              title: t('modal_delete_title'),
              desc: t('modal_delete_desc', { title: clip.title }),
              okText: t('modal_delete_ok'),
              danger: true
            });
            if (ok) {
              await Api.call('delete_clip', clipId);
              showToast(t('toast_clip_deleted'), 'info');
              refreshClipsList();
            }
          }
        });
      });
    });
  }

  // ---------------------------------------------------------------------------
  // 7. STUDIO PLAYER + DRAGGABLE IN/OUT TRIM HANDLES
  // ---------------------------------------------------------------------------
  function initStudioPlayer() {
    const video = document.getElementById('studio-video');
    const btnPlay = document.getElementById('ctrl-btn-play');
    const playIcon = document.getElementById('cinema-play-icon');
    const pauseIcon = document.getElementById('cinema-pause-icon');
    const btnBack5 = document.getElementById('ctrl-btn-back5');
    const btnFwd5 = document.getElementById('ctrl-btn-fwd5');
    const btnPrevFrame = document.getElementById('ctrl-btn-prevframe');
    const btnNextFrame = document.getElementById('ctrl-btn-nextframe');
    const speedSelect = document.getElementById('ctrl-speed-select');
    const btnSnapshot = document.getElementById('ctrl-btn-snapshot');
    const btnFullscreen = document.getElementById('ctrl-btn-fullscreen');
    const videoWrapper = document.getElementById('video-wrapper');
    const overlayControls = document.getElementById('cinema-overlay-controls');

    const seekWrap = document.getElementById('timeline-seek-wrap');
    const cinSeekSlider = document.getElementById('cinema-seek-slider');
    const timelineTrack = document.getElementById('timeline-track');
    const timelinePlayed = document.getElementById('timeline-played');
    const timeCurrent = document.getElementById('player-current-time');
    const timeTotal = document.getElementById('player-total-duration');

    const handleIn = document.getElementById('trim-handle-in');
    const handleOut = document.getElementById('trim-handle-out');

    const btnMute = document.getElementById('ctrl-btn-mute');
    const volSlider = document.getElementById('ctrl-vol-slider');
    const volIcon = document.getElementById('cinema-vol-icon');

    const btnRatio = document.getElementById('btn-ratio-dropdown');
    const menuRatio = document.getElementById('menu-ratio-popover');
    const lblRatio = document.getElementById('current-ratio-label');

    const btnSpeed = document.getElementById('btn-speed-dropdown');
    const menuSpeed = document.getElementById('menu-speed-popover');
    const lblSpeed = document.getElementById('current-speed-label');

    const centerIndicator = document.getElementById('cinema-center-indicator');
    const indWrap = document.getElementById('indicator-icon-wrap');

    if (!video) return;

    let _lastVolume = 1.0;
    let _hideTimer = null;

    function showControlsTemporarily() {
      if (!overlayControls) return;
      overlayControls.classList.remove('controls-hidden');
      clearTimeout(_hideTimer);
      if (!video.paused && !video.ended) {
        _hideTimer = setTimeout(() => {
          if (!video.paused && !video.ended) {
            overlayControls.classList.add('controls-hidden');
          }
        }, 2500);
      }
    }

    function keepControlsVisible() {
      clearTimeout(_hideTimer);
      if (overlayControls) overlayControls.classList.remove('controls-hidden');
    }

    function updatePlayPauseIcons(isPaused) {
      if (playIcon && pauseIcon) {
        playIcon.style.display = isPaused ? 'inline' : 'none';
        pauseIcon.style.display = isPaused ? 'none' : 'inline';
      }
    }

    function flashCenterIndicator(isPaused) {
      if (!centerIndicator || !indWrap) return;
      indWrap.innerHTML = isPaused
        ? '<svg width="32" height="32" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg>'
        : '<svg width="32" height="32" viewBox="0 0 24 24" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"/></svg>';
      centerIndicator.classList.remove('flash');
      void centerIndicator.offsetWidth;
      centerIndicator.classList.add('flash');
      setTimeout(() => { centerIndicator.classList.remove('flash'); }, 360);
    }

    function togglePlay() {
      if (video.paused || video.ended) {
        video.play().then(() => {
          updatePlayPauseIcons(false);
          flashCenterIndicator(false);
          showControlsTemporarily();
        }).catch(() => {});
      } else {
        video.pause();
        updatePlayPauseIcons(true);
        flashCenterIndicator(true);
        keepControlsVisible();
      }
    }

    if (btnPlay) btnPlay.addEventListener('click', togglePlay);

    // Direct mouse-draggable In / Out trim handles on timeline
    function bindTrimHandle(handleEl, which) {
      if (!handleEl || !seekWrap) return;
      handleEl.addEventListener('pointerdown', (e) => {
        e.preventDefault();
        e.stopPropagation();
        keepControlsVisible();
        handleEl.classList.add('dragging');
        if (handleEl.setPointerCapture) {
          try { handleEl.setPointerCapture(e.pointerId); } catch (_) {}
        }

        const onMove = (ev) => {
          const rect = seekWrap.getBoundingClientRect();
          if (rect.width <= 0) return;
          const total = (video && video.duration && !isNaN(video.duration))
            ? video.duration
            : (state.activeClip?.duration || 1);
          const pct = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
          const sec = roundTo(pct * total, 1);

          if (which === 'in') {
            state.trimIn = Math.max(0, Math.min(sec, Math.max(0, state.trimOut - 0.2)));
            if (video.duration) video.currentTime = state.trimIn;
          } else {
            state.trimOut = Math.min(total, Math.max(sec, Math.min(total, state.trimIn + 0.2)));
            if (video.duration) video.currentTime = state.trimOut;
          }
          updateTrimUI();
        };

        const onUp = () => {
          handleEl.classList.remove('dragging');
          window.removeEventListener('pointermove', onMove);
          window.removeEventListener('pointerup', onUp);
          showControlsTemporarily();
        };

        window.addEventListener('pointermove', onMove);
        window.addEventListener('pointerup', onUp);
      });
    }

    bindTrimHandle(handleIn, 'in');
    bindTrimHandle(handleOut, 'out');

    if (videoWrapper) {
      videoWrapper.addEventListener('mousemove', showControlsTemporarily);
      videoWrapper.addEventListener('mouseenter', showControlsTemporarily);
      videoWrapper.addEventListener('mouseleave', () => {
        if (!video.paused && !video.ended && overlayControls) {
          clearTimeout(_hideTimer);
          _hideTimer = setTimeout(() => {
            if (!video.paused && !video.ended) overlayControls.classList.add('controls-hidden');
          }, 900);
        }
      });

      let _clickTimer = null;
      videoWrapper.addEventListener('click', (e) => {
        if (e.target.closest('#cinema-overlay-controls') ||
            e.target.closest('.dropdown-popover-menu') ||
            e.target.closest('button') ||
            e.target.closest('input')) {
          return;
        }
        clearTimeout(_clickTimer);
        _clickTimer = setTimeout(() => togglePlay(), 180);
      });

      videoWrapper.addEventListener('dblclick', (e) => {
        if (e.target.closest('#cinema-overlay-controls') || e.target.closest('button') || e.target.closest('input')) return;
        e.preventDefault();
        clearTimeout(_clickTimer);
        if (!document.fullscreenElement) videoWrapper.requestFullscreen().catch(() => {});
        else document.exitFullscreen().catch(() => {});
      });

      videoWrapper.addEventListener('wheel', (e) => {
        e.preventDefault();
        const delta = e.deltaY < 0 ? 0.05 : -0.05;
        const newVol = Math.max(0, Math.min(1, (video.volume || 1) + delta));
        video.volume = newVol;
        video.muted = (newVol === 0);
        if (volSlider) { volSlider.value = Math.round(newVol * 100); syncFaderTrack(volSlider); }
        updateVolIcon(video.muted, newVol);
        syncSeparateAudioTracks(false);
      }, { passive: false });
    }

    if (btnBack5) btnBack5.addEventListener('click', () => { video.currentTime = Math.max(0, video.currentTime - 5); });
    if (btnFwd5) btnFwd5.addEventListener('click', () => { video.currentTime = Math.min(video.duration || 0, video.currentTime + 5); });
    if (btnPrevFrame) btnPrevFrame.addEventListener('click', () => { video.currentTime = Math.max(0, video.currentTime - 0.0166); });
    if (btnNextFrame) btnNextFrame.addEventListener('click', () => { video.currentTime = Math.min(video.duration || 0, video.currentTime + 0.0166); });

    function updateVolIcon(isMuted, vol) {
      if (!volIcon) return;
      if (isMuted || vol === 0) {
        volIcon.innerHTML = '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/>';
      } else if (vol < 0.5) {
        volIcon.innerHTML = '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>';
      } else {
        volIcon.innerHTML = '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07M19.07 4.93a10 10 0 0 1 0 14.14"/>';
      }
    }

    if (btnMute) {
      btnMute.addEventListener('click', () => {
        if (video.muted || video.volume === 0) {
          video.muted = false;
          video.volume = _lastVolume > 0.05 ? _lastVolume : 1.0;
          if (volSlider) { volSlider.value = Math.round(video.volume * 100); syncFaderTrack(volSlider); }
        } else {
          _lastVolume = video.volume;
          video.muted = true;
          if (volSlider) { volSlider.value = 0; syncFaderTrack(volSlider); }
        }
        updateVolIcon(video.muted, video.volume);
        syncSeparateAudioTracks(false);
      });
    }

    if (volSlider) {
      volSlider.addEventListener('input', (e) => {
        const val = parseFloat(e.target.value) / 100;
        video.volume = val;
        video.muted = (val === 0);
        if (val > 0) _lastVolume = val;
        updateVolIcon(video.muted, val);
        syncSeparateAudioTracks(false);
      });
    }

    if (btnRatio && menuRatio) {
      btnRatio.addEventListener('click', (e) => {
        e.stopPropagation();
        menuRatio.classList.toggle('open');
        if (menuSpeed) menuSpeed.classList.remove('open');
      });

      menuRatio.querySelectorAll('.popover-item').forEach(btn => {
        btn.addEventListener('click', () => {
          menuRatio.querySelectorAll('.popover-item').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          const ratio = btn.getAttribute('data-ratio');
          if (videoWrapper) videoWrapper.setAttribute('data-ratio', ratio);
          if (lblRatio) {
            if (ratio === 'fit') lblRatio.textContent = t('ratio_default');
            else if (ratio === 'fill') lblRatio.textContent = t('ratio_fill_short');
            else lblRatio.textContent = btn.textContent.split(' ')[0];
          }
          menuRatio.classList.remove('open');
        });
      });
    }

    if (btnSpeed && menuSpeed) {
      btnSpeed.addEventListener('click', (e) => {
        e.stopPropagation();
        menuSpeed.classList.toggle('open');
        if (menuRatio) menuRatio.classList.remove('open');
      });

      menuSpeed.querySelectorAll('.popover-item').forEach(btn => {
        btn.addEventListener('click', () => {
          menuSpeed.querySelectorAll('.popover-item').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          const spd = parseFloat(btn.getAttribute('data-speed'));
          video.playbackRate = spd;
          if (lblSpeed) lblSpeed.textContent = `${spd}x`;
          if (speedSelect) speedSelect.value = String(spd);
          menuSpeed.classList.remove('open');
        });
      });
    }

    document.addEventListener('click', (e) => {
      if (menuRatio && !menuRatio.contains(e.target) && e.target !== btnRatio) menuRatio.classList.remove('open');
      if (menuSpeed && !menuSpeed.contains(e.target) && e.target !== btnSpeed) menuSpeed.classList.remove('open');
    });

    if (speedSelect) {
      speedSelect.addEventListener('change', (e) => {
        video.playbackRate = parseFloat(e.target.value);
        if (lblSpeed) lblSpeed.textContent = `${e.target.value}x`;
      });
    }

    if (btnFullscreen) {
      btnFullscreen.addEventListener('click', () => {
        if (!document.fullscreenElement) videoWrapper.requestFullscreen().catch(() => {});
        else document.exitFullscreen().catch(() => {});
      });
    }

    const btnRenameActive = document.getElementById('btn-rename-active-clip');
    if (btnRenameActive) {
      btnRenameActive.addEventListener('click', async () => {
        if (!state.activeClip) return;
        const newTitle = await showRenameModal(state.activeClip.title);
        if (newTitle && newTitle !== state.activeClip.title) {
          const res = await Api.call('rename_clip', state.activeClip.id, newTitle);
          if (res && res.success) {
            state.activeClip.title = newTitle;
            const titleEl = document.getElementById('player-clip-title');
            if (titleEl) titleEl.textContent = newTitle;
            showToast(t('toast_renamed', { title: newTitle }), 'success');
            refreshClipsList();
          }
        }
      });
    }

    video.addEventListener('timeupdate', () => {
      const cur = video.currentTime || 0;
      const dur = video.duration || 1;
      const pct = (cur / dur) * 100;

      if (cinSeekSlider && !cinSeekSlider.matches(':active')) cinSeekSlider.value = pct;
      if (timelinePlayed) timelinePlayed.style.width = `${pct}%`;
      if (timeCurrent) timeCurrent.innerText = formatDurationPrecise(cur);

      syncSeparateAudioTracks(false);
    });

    video.addEventListener('loadedmetadata', () => {
      if (timeTotal) timeTotal.innerText = formatDurationPrecise(video.duration || 0);
      state.trimIn = 0;
      state.trimOut = roundTo(video.duration || 0, 1);
      updateTrimUI();
    });

    video.addEventListener('play', () => {
      updatePlayPauseIcons(false);
      notifyUiPlayback(true);
      syncSeparateAudioTracks(true);
      showControlsTemporarily();
    });
    video.addEventListener('pause', () => {
      updatePlayPauseIcons(true);
      pauseAllSeparateAudio();
      notifyUiPlayback(false);
      keepControlsVisible();
    });
    video.addEventListener('ended', () => {
      updatePlayPauseIcons(true);
      pauseAllSeparateAudio();
      notifyUiPlayback(false);
      keepControlsVisible();
    });
    video.addEventListener('seeking', () => syncSeparateAudioTracks(true));
    video.addEventListener('seeked', () => syncSeparateAudioTracks(true));
    video.addEventListener('ratechange', () => syncSeparateAudioTracks(true));

    if (cinSeekSlider) {
      cinSeekSlider.addEventListener('input', (e) => {
        const pct = parseFloat(e.target.value);
        if (video.duration && !isNaN(video.duration)) {
          video.currentTime = (pct / 100) * video.duration;
        }
      });
    }

    if (timelineTrack) {
      timelineTrack.addEventListener('click', (e) => {
        const rect = timelineTrack.getBoundingClientRect();
        const pos = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
        video.currentTime = pos * (video.duration || 0);
      });
    }

    if (btnSnapshot) btnSnapshot.addEventListener('click', takeVideoSnapshot);

    initTrimmerSidebar();
  }

  // ---------------------------------------------------------------------------
  // 8. LIVE 3-TRACK AUDIO MIXER
  // ---------------------------------------------------------------------------
  function getAudioTrackElements() {
    return {
      game: document.getElementById('audio-track-game'),
      discord: document.getElementById('audio-track-discord'),
      mic: document.getElementById('audio-track-mic')
    };
  }

  function pauseAllSeparateAudio() {
    Object.values(getAudioTrackElements()).forEach(a => {
      if (a && !a.paused) { try { a.pause(); } catch (_) {} }
    });
  }

  function ensureSeparateTracksLoaded() {
    if (!state.activeClip || !state.mixer.isMultitrack) return;
    if (state.mixer.tracksLoadedForClipId === state.activeClip.id) return;
    const els = getAudioTrackElements();
    const cid = encodeURIComponent(state.activeClip.id);
    if (els.game) { els.game.src = `/audio_track/${cid}/game`; els.game.load(); }
    if (els.discord) { els.discord.src = `/audio_track/${cid}/discord`; els.discord.load(); }
    if (els.mic) { els.mic.src = `/audio_track/${cid}/mic`; els.mic.load(); }
    state.mixer.tracksLoadedForClipId = state.activeClip.id;
  }

  function shouldUseSeparateTracks() {
    if (!state.mixer.isMultitrack) return false;
    const m = state.mixer;
    return !(
      m.game.enabled && m.discord.enabled && m.mic.enabled &&
      m.game.volume === 100 && m.discord.volume === 100 && m.mic.volume === 100
    );
  }

  function syncSeparateAudioTracks(forceAlign = false) {
    const video = document.getElementById('studio-video');
    if (!video) return;

    const useSep = shouldUseSeparateTracks();
    state.mixer.usingSeparateTracks = useSep;

    const els = getAudioTrackElements();
    const masterVol = video.volume !== undefined ? video.volume : 1.0;

    if (!useSep) {
      const volSlider = document.getElementById('ctrl-vol-slider');
      const sliderVal = volSlider ? parseFloat(volSlider.value) / 100 : 1.0;
      video.muted = (sliderVal === 0);
      pauseAllSeparateAudio();
      return;
    }

    ensureSeparateTracksLoaded();
    video.muted = true;

    ['game', 'discord', 'mic'].forEach(ch => {
      const audioEl = els[ch];
      const cfg = state.mixer[ch];
      if (!audioEl) return;

      audioEl.playbackRate = video.playbackRate || 1.0;
      const effVol = cfg.enabled ? Math.max(0, Math.min(1, (cfg.volume / 100) * masterVol)) : 0;
      audioEl.volume = effVol;
      audioEl.muted = !cfg.enabled || effVol === 0;

      if (!cfg.enabled || video.paused || video.ended) {
        if (!audioEl.paused) { try { audioEl.pause(); } catch (_) {} }
        return;
      }

      const drift = Math.abs((audioEl.currentTime || 0) - (video.currentTime || 0));
      if (forceAlign || drift > 0.08) {
        try { if (audioEl.readyState >= 1) audioEl.currentTime = video.currentTime || 0; } catch (_) {}
      }
      if (audioEl.paused) audioEl.play().catch(() => {});
    });
  }

  function updateMixerUI() {
    const channels = [
      { key: 'game', btn: 'btn-mix-game', pill: 'pill-mix-game', slider: 'slider-mix-game', val: 'val-mix-game', label: t('mix_game') },
      { key: 'discord', btn: 'btn-mix-discord', pill: 'pill-mix-discord', slider: 'slider-mix-discord', val: 'val-mix-discord', label: t('mix_discord') },
      { key: 'mic', btn: 'btn-mix-mic', pill: 'pill-mix-mic', slider: 'slider-mix-mic', val: 'val-mix-mic', label: t('mix_mic') }
    ];

    const activeLabels = [];
    const mutedLabels = [];

    channels.forEach(c => {
      const st = state.mixer[c.key];
      const btn = document.getElementById(c.btn);
      const pill = document.getElementById(c.pill);
      const slider = document.getElementById(c.slider);
      const valEl = document.getElementById(c.val);

      if (btn) {
        btn.classList.toggle('active', st.enabled);
        btn.classList.toggle('muted', !st.enabled);
      }
      if (pill) pill.textContent = st.enabled ? t('mix_state_on') : t('mix_state_off');
      if (slider) { slider.value = String(st.volume); syncFaderTrack(slider); }
      if (valEl) valEl.textContent = `${st.volume}%`;

      if (st.enabled) activeLabels.push(c.label);
      else mutedLabels.push(c.label);
    });

    const summary = document.getElementById('export-audio-summary');
    if (summary) {
      if (activeLabels.length === 0) {
        summary.textContent = t('mix_summary_all_muted');
      } else if (mutedLabels.length === 0) {
        summary.textContent = t('mix_summary_active', { active: activeLabels.join(' + ') });
      } else {
        summary.textContent = t('mix_summary_partial', { active: activeLabels.join(' + '), muted: mutedLabels.join(', ') });
      }
    }

    syncSeparateAudioTracks(true);
  }

  function initAudioMixerControls() {
    const map = [
      { key: 'game', btn: 'btn-mix-game', slider: 'slider-mix-game' },
      { key: 'discord', btn: 'btn-mix-discord', slider: 'slider-mix-discord' },
      { key: 'mic', btn: 'btn-mix-mic', slider: 'slider-mix-mic' }
    ];

    map.forEach(item => {
      const btn = document.getElementById(item.btn);
      const slider = document.getElementById(item.slider);

      if (btn) {
        btn.addEventListener('click', () => {
          state.mixer[item.key].enabled = !state.mixer[item.key].enabled;
          updateMixerUI();
        });
      }
      if (slider) {
        slider.addEventListener('input', (e) => {
          const v = parseInt(e.target.value, 10);
          state.mixer[item.key].volume = isNaN(v) ? 100 : v;
          if (v === 0) state.mixer[item.key].enabled = false;
          else if (!state.mixer[item.key].enabled && v > 0) state.mixer[item.key].enabled = true;
          updateMixerUI();
        });
      }
    });
  }

  function loadClipIntoPlayer(clip) {
    pauseAllSeparateAudio();
    state.activeClip = clip;

    const tracks = Array.isArray(clip.audio_tracks) ? clip.audio_tracks : [];
    const isMulti = tracks.includes('game') && tracks.includes('discord') && tracks.includes('mic');
    state.mixer.isMultitrack = isMulti;
    state.mixer.usingSeparateTracks = false;
    state.mixer.tracksLoadedForClipId = null;
    state.mixer.game = { enabled: true, volume: 100 };
    state.mixer.discord = { enabled: true, volume: 100 };
    state.mixer.mic = { enabled: true, volume: 100 };

    const mixerBar = document.getElementById('player-audio-mixer');
    const mixerBadge = document.getElementById('mixer-mode-badge');
    if (mixerBar) mixerBar.style.display = isMulti ? 'flex' : 'none';
    if (mixerBadge) mixerBadge.textContent = clip.has_separate_discord ? t('track_3_badge') : t('track_sys_mic_badge');

    Object.values(getAudioTrackElements()).forEach(a => {
      if (a) { a.removeAttribute('src'); a.load(); }
    });

    const video = document.getElementById('studio-video');
    const title = document.getElementById('player-clip-title');
    const game = document.getElementById('player-game-badge');
    const resFps = document.getElementById('player-res-fps');
    const size = document.getElementById('player-size');

    if (title) title.innerText = clip.title || t('hero_clips_unit');
    if (game) game.innerText = clip.game || 'Genel_Oyun';
    if (resFps) resFps.innerText = `${clip.resolution || '1080p'} • ${clip.fps || 60} FPS`;
    if (size) size.innerText = `${clip.size_mb || 0} MB`;

    state.trimIn = 0;
    state.trimOut = roundTo(clip.duration || 0, 1);

    if (video) {
      video.muted = false;
      video.src = `/stream/${encodeURIComponent(clip.id)}`;
      video.load();
      video.play().catch(() => {});
    }

    updateTrimUI();
    updateMixerUI();
  }

  function parseTimeString(str) {
    if (!str) return null;
    const parts = String(str).trim().split(':');
    if (parts.length === 2) {
      const m = parseFloat(parts[0]);
      const s = parseFloat(parts[1]);
      if (!isNaN(m) && !isNaN(s)) return Math.max(0, m * 60 + s);
    }
    const v = parseFloat(str);
    return isNaN(v) ? null : Math.max(0, v);
  }

  function initTrimmerSidebar() {
    const btnSetIn = document.getElementById('btn-set-trim-in');
    const btnSetOut = document.getElementById('btn-set-trim-out');
    const inInput = document.getElementById('trim-in-time');
    const outInput = document.getElementById('trim-out-time');
    const video = document.getElementById('studio-video');

    if (btnSetIn && video) {
      btnSetIn.addEventListener('click', () => {
        state.trimIn = roundTo(video.currentTime, 1);
        if (state.trimIn >= state.trimOut) state.trimOut = roundTo(video.duration || state.trimIn + 0.5, 1);
        updateTrimUI();
      });
    }

    if (btnSetOut && video) {
      btnSetOut.addEventListener('click', () => {
        state.trimOut = roundTo(video.currentTime, 1);
        if (state.trimOut <= state.trimIn) state.trimIn = 0;
        updateTrimUI();
      });
    }

    if (inInput) {
      inInput.addEventListener('change', () => {
        const parsed = parseTimeString(inInput.value);
        if (parsed !== null) {
          state.trimIn = Math.max(0, Math.min(parsed, Math.max(0, state.trimOut - 0.1)));
          updateTrimUI();
        }
      });
    }

    if (outInput) {
      outInput.addEventListener('change', () => {
        const parsed = parseTimeString(outInput.value);
        const total = (video && video.duration) ? video.duration : (state.activeClip?.duration || 999);
        if (parsed !== null) {
          state.trimOut = Math.min(total, Math.max(parsed, state.trimIn + 0.1));
          updateTrimUI();
        }
      });
    }

    const btnTrimNew = document.getElementById('btn-do-trim-new');
    if (btnTrimNew) {
      btnTrimNew.addEventListener('click', async () => {
        if (!state.activeClip) return;
        const incGame = state.mixer.game.enabled;
        const incDiscord = state.mixer.discord.enabled;
        const incMic = state.mixer.mic.enabled;
        btnTrimNew.disabled = true;
        btnTrimNew.innerText = t('trim_btn_trimming');

        const res = await Api.call(
          'trim_clip',
          state.activeClip.id,
          state.trimIn,
          state.trimOut,
          false,
          !incMic,
          incGame,
          incDiscord,
          incMic
        );
        btnTrimNew.disabled = false;
        btnTrimNew.innerText = t('trim_btn_new');

        if (res && res.success) {
          showToast(t('toast_trim_saved'), 'success');
          await refreshClipsList();
        } else {
          showToast(t('toast_trim_error', { err: (res && res.error) || t('err_unknown') }), 'error');
        }
      });
    }

    const btnTrimOverwrite = document.getElementById('btn-do-trim-overwrite');
    if (btnTrimOverwrite) {
      btnTrimOverwrite.addEventListener('click', async () => {
        if (!state.activeClip) return;
        const ok = await showConfirmModal({
          title: t('modal_overwrite_title'),
          desc: t('modal_overwrite_desc'),
          okText: t('modal_overwrite_ok'),
          danger: true
        });
        if (!ok) return;

        const incGame = state.mixer.game.enabled;
        const incDiscord = state.mixer.discord.enabled;
        const incMic = state.mixer.mic.enabled;
        btnTrimOverwrite.disabled = true;
        btnTrimOverwrite.innerText = t('trim_btn_overwriting');

        const res = await Api.call(
          'trim_clip',
          state.activeClip.id,
          state.trimIn,
          state.trimOut,
          true,
          !incMic,
          incGame,
          incDiscord,
          incMic
        );
        btnTrimOverwrite.disabled = false;
        btnTrimOverwrite.innerText = t('trim_btn_overwrite');

        if (res && res.success) {
          showToast(t('toast_trim_overwritten'), 'success');
          await refreshClipsList();
          loadClipIntoPlayer(res.clip || state.activeClip);
        }
      });
    }

    const btnDisc10 = document.getElementById('btn-discord-10mb');
    const btnDisc25 = document.getElementById('btn-discord-25mb');

    if (btnDisc10) {
      btnDisc10.addEventListener('click', async () => {
        if (!state.activeClip) return;
        showToast(t('toast_compressing_10'), 'info');
        const res = await Api.call(
          'compress_clip',
          state.activeClip.id,
          10,
          state.mixer.game.enabled,
          state.mixer.discord.enabled,
          state.mixer.mic.enabled
        );
        if (res && res.success) {
          showToast(t('toast_compressed_10', { size: res.size_mb }), 'success');
          refreshClipsList();
        } else {
          showToast(t('toast_compress_error', { err: (res && res.error) || t('err_unknown') }), 'error');
        }
      });
    }

    if (btnDisc25) {
      btnDisc25.addEventListener('click', async () => {
        if (!state.activeClip) return;
        showToast(t('toast_compressing_25'), 'info');
        const res = await Api.call(
          'compress_clip',
          state.activeClip.id,
          25,
          state.mixer.game.enabled,
          state.mixer.discord.enabled,
          state.mixer.mic.enabled
        );
        if (res && res.success) {
          showToast(t('toast_compressed_25', { size: res.size_mb }), 'success');
          refreshClipsList();
        } else {
          showToast(t('toast_compress_error', { err: (res && res.error) || t('err_unknown') }), 'error');
        }
      });
    }

    const btnExportMix = document.getElementById('btn-export-audio-mix');
    if (btnExportMix) {
      btnExportMix.addEventListener('click', async () => {
        if (!state.activeClip) return;
        btnExportMix.disabled = true;
        showToast(t('toast_exporting_audio'), 'info');
        const res = await Api.call(
          'export_with_audio_mix',
          state.activeClip.id,
          state.mixer.game.enabled,
          state.mixer.discord.enabled,
          state.mixer.mic.enabled,
          true
        );
        btnExportMix.disabled = false;
        if (res && res.success) {
          const modeLabel = res.lossless_audio ? t('export_mode_lossless') : t('export_mode_mix');
          showToast(t('toast_export_done', { mode: modeLabel, size: res.size_mb }), 'success');
        } else {
          showToast(t('toast_export_error', { err: (res && res.error) || t('err_unknown') }), 'error');
        }
      });
    }

    const btnCopyPlayer = document.getElementById('btn-player-copy-clipboard');
    if (btnCopyPlayer) {
      btnCopyPlayer.addEventListener('click', async () => {
        if (!state.activeClip) return;
        const customMix = state.mixer.isMultitrack && (
          !state.mixer.game.enabled || !state.mixer.discord.enabled || !state.mixer.mic.enabled
        );
        if (customMix) {
          showToast(t('toast_preparing_copy'), 'info');
          const res = await Api.call(
            'export_with_audio_mix',
            state.activeClip.id,
            state.mixer.game.enabled,
            state.mixer.discord.enabled,
            state.mixer.mic.enabled,
            true
          );
          if (res && res.success) {
            showToast(t('toast_copy_selected_ok'), 'success');
          } else {
            showToast(t('toast_copy_error', { err: (res && res.error) || t('err_unknown') }), 'error');
          }
        } else {
          const ok = await Api.call('copy_to_clipboard', state.activeClip.id);
          if (ok && ok.success !== false) {
            showToast(t('toast_video_copied'), 'success');
          }
        }
      });
    }
  }

  function updateTrimUI() {
    const durEl = document.getElementById('trim-selected-duration');
    const inInput = document.getElementById('trim-in-time');
    const outInput = document.getElementById('trim-out-time');
    const region = document.getElementById('timeline-trim-region');
    const handleIn = document.getElementById('trim-handle-in');
    const handleOut = document.getElementById('trim-handle-out');
    const video = document.getElementById('studio-video');
    const total = (video && video.duration && !isNaN(video.duration))
      ? video.duration
      : (state.activeClip?.duration || 1);

    const diff = Math.max(0, state.trimOut - state.trimIn);
    if (durEl) durEl.innerText = `${diff.toFixed(1)} ${t('unit_sec')}`;
    if (inInput) inInput.value = formatDurationPrecise(state.trimIn);
    if (outInput) outInput.value = formatDurationPrecise(state.trimOut);

    const leftPct = Math.max(0, Math.min(100, (state.trimIn / total) * 100));
    const rightPct = Math.max(leftPct, Math.min(100, (state.trimOut / total) * 100));

    if (region) {
      region.style.left = `${leftPct}%`;
      region.style.width = `${Math.max(0, rightPct - leftPct)}%`;
    }
    if (handleIn) handleIn.style.left = `${leftPct}%`;
    if (handleOut) handleOut.style.left = `${rightPct}%`;
  }

  function takeVideoSnapshot() {
    const video = document.getElementById('studio-video');
    if (!video || !video.videoWidth) return;

    try {
      const canvas = document.createElement('canvas');
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);

      canvas.toBlob(async (blob) => {
        if (!blob) return;
        try {
          await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]);
          showToast(t('toast_snapshot_copied'), 'success');
        } catch (_) {
          showToast(t('toast_snapshot_taken'), 'info');
        }
      });
    } catch (e) {
      console.warn('Snapshot error:', e);
    }
  }

  // ---------------------------------------------------------------------------
  // 9. TAMPON MERKEZİ & BOTTOM STUDIO DOCK BAR
  // ---------------------------------------------------------------------------
  async function toggleReplayBufferAction() {
    if (state.bufferStatus.is_running) {
      await Api.call('stop_buffer');
      showToast(t('toast_buffer_stopped'), 'info');
    } else {
      await Api.call('start_buffer');
      showToast(t('toast_buffer_started'), 'success');
    }
    pollDiagnostics();
  }

  async function triggerInstantClipAction(btnEl, restoreHtml) {
    if (btnEl) btnEl.disabled = true;
    showToast(t('toast_clip_saving'), 'info');
    const res = await Api.call('trigger_clip', state.selectedDuration, true);
    if (btnEl) {
      btnEl.disabled = false;
      if (restoreHtml) btnEl.innerHTML = restoreHtml;
    }

    if (res && res.success && res.clip) {
      showToast(t('toast_clip_saved', { title: res.clip.title }), 'success');
      await refreshClipsList();
    } else {
      const errMsg = (res && res.error) ? res.error : t('toast_clip_failed');
      showToast(errMsg, 'error');
      pollDiagnostics();
    }
  }

  function setSelectedDuration(secVal, persist = true) {
    const sec = parseInt(secVal, 10) || 30;
    state.selectedDuration = sec;

    document.querySelectorAll('#default-duration-selector .filter-pill').forEach(b => {
      b.classList.toggle('active', parseInt(b.getAttribute('data-sec'), 10) === sec);
    });
    document.querySelectorAll('#dock-duration-pills .dock-pill').forEach(b => {
      b.classList.toggle('active', parseInt(b.getAttribute('data-sec'), 10) === sec);
    });

    if (persist) {
      state.config.default_clip_seconds = sec;
      Api.call('save_config', state.config);
    }
  }

  function initTamponCenter() {
    const btnToggle = document.getElementById('btn-hero-toggle-buffer');
    const btnTrigger = document.getElementById('btn-hero-trigger-clip');

    if (btnToggle) btnToggle.addEventListener('click', toggleReplayBufferAction);
    if (btnTrigger) {
      btnTrigger.addEventListener('click', () => {
        const orig = `${SVG_ICONS.bolt}<span data-i18n="btn_capture_now">${escapeHtml(t('btn_capture_now'))}</span>`;
        btnTrigger.innerHTML = `${SVG_ICONS.bolt}<span>${escapeHtml(t('btn_saving'))}</span>`;
        triggerInstantClipAction(btnTrigger, orig);
      });
    }

    document.querySelectorAll('#default-duration-selector .filter-pill').forEach(btn => {
      btn.addEventListener('click', () => setSelectedDuration(btn.getAttribute('data-sec'), true));
    });
  }

  function initStudioDock() {
    const btnDockToggle = document.getElementById('dock-btn-toggle-buffer');
    const btnDockClip = document.getElementById('dock-btn-clip');
    const btnDockMic = document.getElementById('dock-ch-mic');

    if (btnDockToggle) btnDockToggle.addEventListener('click', toggleReplayBufferAction);
    if (btnDockClip) {
      btnDockClip.addEventListener('click', () => {
        const hk = state.config.hotkey_clip_default || 'F8';
        const orig = `${SVG_ICONS.bolt}<span><span data-i18n="dock_clip_btn">${escapeHtml(t('dock_clip_btn'))}</span> (<span id="dock-hotkey-label">${escapeHtml(hk)}</span>)</span>`;
        btnDockClip.innerHTML = `${SVG_ICONS.bolt}<span>${escapeHtml(t('btn_saving'))}</span>`;
        triggerInstantClipAction(btnDockClip, orig);
      });
    }

    document.querySelectorAll('#dock-duration-pills .dock-pill').forEach(btn => {
      btn.addEventListener('click', () => setSelectedDuration(btn.getAttribute('data-sec'), true));
    });

    if (btnDockMic) {
      btnDockMic.addEventListener('click', () => {
        const nextMic = !(state.config.mic_enabled !== false);
        state.config.mic_enabled = nextMic;
        Api.call('save_config', state.config);
        updateDockMicPill();
        showToast(nextMic ? t('toast_mic_on') : t('toast_mic_off'), 'info');
      });
    }
  }

  function updateDockMicPill() {
    const micPill = document.getElementById('dock-ch-mic');
    if (!micPill) return;
    const enabled = state.config.mic_enabled !== false;
    micPill.classList.toggle('active', enabled);
    micPill.classList.toggle('muted', !enabled);
  }

  // ---------------------------------------------------------------------------
  // 10. HOTKEYS & AUDIO SLIDERS
  // ---------------------------------------------------------------------------
  function initHotkeysAndAudio() {
    document.querySelectorAll('.hotkey-card-item').forEach(card => {
      card.addEventListener('click', () => openKeyRecordModal(card.getAttribute('data-action')));
    });

    const bindVolSlider = (sliderId, valId, cfgKey) => {
      const s = document.getElementById(sliderId);
      const v = document.getElementById(valId);
      if (s && v) {
        s.addEventListener('input', (e) => {
          v.innerText = `${e.target.value}%`;
          state.config[cfgKey] = parseInt(e.target.value, 10);
          syncFaderTrack(s);
        });
        s.addEventListener('change', () => Api.call('save_config', state.config));
      }
    };

    bindVolSlider('slider-game-audio', 'val-game-audio', 'game_audio_volume');
    bindVolSlider('slider-discord-audio', 'val-discord-audio', 'discord_audio_volume');
    bindVolSlider('slider-mic-audio', 'val-mic-audio', 'mic_audio_volume');

    const checkCue = document.getElementById('check-audio-cue');
    if (checkCue) {
      checkCue.addEventListener('change', (e) => {
        state.config.audio_cue_enabled = e.target.checked;
        Api.call('save_config', state.config);
      });
    }

    const btnTestCue = document.getElementById('btn-test-audio-cue');
    if (btnTestCue) btnTestCue.addEventListener('click', () => Api.call('play_audio_cue_test'));
  }

  function openKeyRecordModal(action) {
    state.isRecordingKey = true;
    state.recordingTarget = action;
    const modal = document.getElementById('key-record-modal');
    const title = document.getElementById('modal-key-title');

    const actionNames = {
      'hotkey_clip_default': t('hk_clip_default_modal'),
      'hotkey_clip_15s': t('hk_clip_15s_modal'),
      'hotkey_clip_30s': t('hk_clip_30s_modal'),
      'hotkey_clip_60s': t('hk_clip_60s_modal'),
      'hotkey_screenshot': t('hk_screenshot_modal'),
      'hotkey_mic_toggle': t('hk_mic_toggle_modal')
    };

    if (title) title.innerText = actionNames[action] || t('modal_key_assign');
    if (modal) modal.style.display = 'flex';
    Api.call('start_hotkey_recording', action);
  }

  function closeKeyRecordModal() {
    state.isRecordingKey = false;
    state.recordingTarget = null;
    const modal = document.getElementById('key-record-modal');
    if (modal) modal.style.display = 'none';
    Api.call('cancel_hotkey_recording');
  }

  // ---------------------------------------------------------------------------
  // 11. THEMED MODALS (ZERO NATIVE POPUPS)
  // ---------------------------------------------------------------------------
  function showConfirmModal({ title, desc, okText, cancelText, danger = false }) {
    return new Promise(resolve => {
      const modal = document.getElementById('revs-confirm-modal');
      const titleEl = document.getElementById('confirm-modal-title');
      const descEl = document.getElementById('confirm-modal-desc');
      const btnCancel = document.getElementById('confirm-modal-cancel');
      const btnOk = document.getElementById('confirm-modal-ok');

      if (!modal) { resolve(false); return; }

      if (titleEl) titleEl.textContent = title || t('modal_confirm_title');
      if (descEl) descEl.textContent = desc || t('modal_confirm_desc');
      if (btnOk) {
        btnOk.textContent = okText || t('modal_confirm');
        btnOk.className = danger ? 'btn btn-danger-confirm' : 'btn btn-primary';
      }
      if (btnCancel) btnCancel.textContent = cancelText || t('modal_cancel');

      modal.style.display = 'flex';

      function cleanup(res) {
        modal.style.display = 'none';
        btnOk.removeEventListener('click', onOk);
        btnCancel.removeEventListener('click', onCancel);
        window.removeEventListener('keydown', onKey);
        resolve(res);
      }

      function onOk() { cleanup(true); }
      function onCancel() { cleanup(false); }
      function onKey(e) {
        if (e.key === 'Escape') cleanup(false);
        if (e.key === 'Enter') cleanup(true);
      }

      btnOk.addEventListener('click', onOk);
      btnCancel.addEventListener('click', onCancel);
      window.addEventListener('keydown', onKey);
    });
  }

  function showRenameModal(currentTitle = '') {
    return new Promise(resolve => {
      const modal = document.getElementById('revs-rename-modal');
      const input = document.getElementById('rename-modal-input');
      const btnCancel = document.getElementById('rename-modal-cancel');
      const btnSave = document.getElementById('rename-modal-save');

      if (!modal || !input) { resolve(null); return; }

      input.value = currentTitle;
      modal.style.display = 'flex';
      setTimeout(() => { input.focus(); input.select(); }, 50);

      function cleanup(val) {
        modal.style.display = 'none';
        btnSave.removeEventListener('click', onSave);
        btnCancel.removeEventListener('click', onCancel);
        window.removeEventListener('keydown', onKey);
        resolve(val);
      }

      function onSave() {
        const val = input.value.trim();
        if (val) cleanup(val);
      }
      function onCancel() { cleanup(null); }
      function onKey(e) {
        if (e.key === 'Escape') cleanup(null);
        if (e.key === 'Enter') onSave();
      }

      btnSave.addEventListener('click', onSave);
      btnCancel.addEventListener('click', onCancel);
      window.addEventListener('keydown', onKey);
    });
  }

  function initModals() {
    const btnCancel = document.getElementById('btn-cancel-key-record');
    if (btnCancel) btnCancel.addEventListener('click', closeKeyRecordModal);
  }

  // ---------------------------------------------------------------------------
  // 12. VERTICAL SETTINGS & SEGMENTED BUTTON GROUPS
  // ---------------------------------------------------------------------------
  function initSettingsAndThemes() {
    document.querySelectorAll('.settings-tab-btn[data-subtab]').forEach(btn => {
      btn.addEventListener('click', () => {
        const targetSubtab = btn.getAttribute('data-subtab');
        document.querySelectorAll('.settings-tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.settings-pane').forEach(p => p.classList.remove('active'));
        btn.classList.add('active');
        const targetPane = document.getElementById(targetSubtab);
        if (targetPane) targetPane.classList.add('active');
      });
    });

    document.querySelectorAll('.theme-card').forEach(card => {
      card.addEventListener('click', () => {
        const themeId = card.getAttribute('data-theme-id');
        applyTheme(themeId, true);
        showToast(t('toast_theme_applied', { name: card.querySelector('strong').textContent }), 'success');
      });
    });

    document.querySelectorAll('.bg-style-card').forEach(card => {
      card.addEventListener('click', () => {
        const bgId = card.getAttribute('data-bg-style-id');
        applyBgStyle(bgId);
        state.config.bg_style = bgId;
        Api.call('save_config', state.config);
        showToast(t('toast_ambient_applied', { name: card.querySelector('strong').textContent }), 'info');
      });
    });

    // Clickable Segmented Control Groups (including instant zero-reload Language selector)
    document.querySelectorAll('.seg-group[data-config-key]').forEach(group => {
      const cfgKey = group.getAttribute('data-config-key');
      const valType = group.getAttribute('data-value-type') || 'string';
      group.querySelectorAll('.seg-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
          group.querySelectorAll('.seg-btn').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          const raw = btn.getAttribute('data-value');
          const val = valType === 'int' ? parseInt(raw, 10) : raw;
          state.config[cfgKey] = val;

          if (cfgKey === 'language') {
            if (window.RevsI18n && (val === 'tr' || val === 'en')) {
              window.RevsI18n.setLang(val, val);
            }
            const res = await Api.call('save_config', state.config);
            if (window.RevsI18n) {
              window.RevsI18n.setLang(val, res && res.effective_language);
            }
            pollDiagnostics();
            showToast(t('toast_lang_updated'), 'info');
            return;
          }

          Api.call('save_config', state.config);
          updateDockCodecBadge();
          showToast(t('toast_setting_saved'), 'info');
        });
      });
    });

    const audioDevSelect = document.getElementById('setting-audio-device');
    if (audioDevSelect) {
      Api.call('get_audio_devices').then(devs => {
        if (devs && devs.length) {
          audioDevSelect.innerHTML = `<option value="auto">${escapeHtml(t('mic_auto_detect'))}</option>`;
          devs.forEach(d => {
            const opt = document.createElement('option');
            opt.value = d;
            opt.textContent = d;
            audioDevSelect.appendChild(opt);
          });
          if (state.config.audio_input_device) audioDevSelect.value = state.config.audio_input_device;
        }
      });
      audioDevSelect.addEventListener('change', (e) => {
        state.config.audio_input_device = e.target.value;
        Api.call('save_config', state.config);
        showToast(t('toast_setting_saved'), 'info');
      });
    }

    const checkOnlyInGame = document.getElementById('setting-only-in-game');
    if (checkOnlyInGame) {
      checkOnlyInGame.addEventListener('change', (e) => {
        state.config.only_record_in_game = e.target.checked;
        Api.call('save_config', state.config);
        showToast(t('toast_setting_saved'), 'info');
      });
    }

    const btnOpenLib = document.getElementById('btn-open-library-folder');
    if (btnOpenLib) btnOpenLib.addEventListener('click', () => Api.call('open_folder', 'library'));
  }

  function syncSegGroupUI(cfgKey, value) {
    const group = document.querySelector(`.seg-group[data-config-key="${cfgKey}"]`);
    if (!group || value === undefined || value === null) return;
    const strVal = String(value);
    group.querySelectorAll('.seg-btn').forEach(b => {
      b.classList.toggle('active', b.getAttribute('data-value') === strVal);
    });
  }

  function updateDockCodecBadge() {
    const badge = document.getElementById('dock-codec-badge');
    const sbEncFps = document.getElementById('sidebar-enc-fps');
    const aspect = (state.config.aspect_mode || 'stretch_16_9') === 'stretch_16_9' ? '4:3 → 16:9' : t('dock_aspect_original');
    const enc = (state.bufferStatus.encoder || state.config.hw_encoder || 'NVENC').toUpperCase();
    const fps = state.config.fps || 60;
    if (badge) badge.innerText = `${aspect} • ${enc}`;
    if (sbEncFps) sbEncFps.innerText = `${enc} • ${fps} FPS`;
  }

  // ---------------------------------------------------------------------------
  // 13. DATA REFRESH & DIAGNOSTICS SYNC (SIDEBAR + DOCK + TAMPON)
  // ---------------------------------------------------------------------------
  async function refreshAllData() {
    const cfg = await Api.call('get_config');
    if (cfg) {
      state.config = cfg;
      applyConfigToUI(cfg);
    }
    await refreshClipsList();
    await pollDiagnostics();
  }

  function applyConfigToUI(cfg) {
    if (cfg.theme) applyTheme(cfg.theme, false);
    if (cfg.bg_style) applyBgStyle(cfg.bg_style);
    if (cfg.default_clip_seconds) setSelectedDuration(cfg.default_clip_seconds, false);

    const keys = ['hotkey_clip_default', 'hotkey_clip_15s', 'hotkey_clip_30s', 'hotkey_clip_60s', 'hotkey_screenshot', 'hotkey_mic_toggle'];
    keys.forEach(k => {
      const el = document.getElementById(`badge-${k}`);
      if (el && cfg[k]) el.innerText = cfg[k];
    });

    const dockHk = document.getElementById('dock-hotkey-label');
    if (dockHk && cfg.hotkey_clip_default) dockHk.innerText = cfg.hotkey_clip_default;

    syncSegGroupUI('language', cfg.language || 'auto');
    syncSegGroupUI('game_audio_source', cfg.game_audio_source || 'active_game');
    syncSegGroupUI('hw_encoder', cfg.hw_encoder || 'auto');
    syncSegGroupUI('resolution', cfg.resolution || '1080p');
    syncSegGroupUI('aspect_mode', cfg.aspect_mode || 'stretch_16_9');
    syncSegGroupUI('fps', cfg.fps || 60);
    syncSegGroupUI('bitrate_mbps', cfg.bitrate_mbps || 15);
    syncSegGroupUI('storage_quota_gb', cfg.storage_quota_gb !== undefined ? cfg.storage_quota_gb : 50);

    const setVol = (sId, vId, val) => {
      const s = document.getElementById(sId);
      const v = document.getElementById(vId);
      if (s && val !== undefined) { s.value = val; syncFaderTrack(s); }
      if (v && val !== undefined) v.innerText = `${val}%`;
    };
    setVol('slider-game-audio', 'val-game-audio', cfg.game_audio_volume);
    setVol('slider-discord-audio', 'val-discord-audio', cfg.discord_audio_volume);
    setVol('slider-mic-audio', 'val-mic-audio', cfg.mic_audio_volume);

    const checkOnly = document.getElementById('setting-only-in-game');
    if (checkOnly && cfg.only_record_in_game !== undefined) checkOnly.checked = cfg.only_record_in_game;

    const checkCue = document.getElementById('check-audio-cue');
    if (checkCue && cfg.audio_cue_enabled !== undefined) checkCue.checked = cfg.audio_cue_enabled;

    updateDockMicPill();
    updateDockCodecBadge();
    updateDefaultDurHint();
  }

  function applyStatusToUI(st) {
    if (!st) return;
    state.bufferStatus = st;

    const gameName = st.current_game || 'Genel_Oyun';
    const maxSec = st.max_buffer_seconds || 120;
    const curSec = Math.min(maxSec, Math.round(st.buffered_seconds || 0));
    const pct = Math.max(0, Math.min(100, (curSec / maxSec) * 100));
    const ramStr = `${st.buffer_mb || 0} MB`;

    const titlePill = document.getElementById('titlebar-game-text');
    if (titlePill) titlePill.innerText = gameName;

    // Sidebar Live Card & Nav Dot
    const sbGame = document.getElementById('sidebar-game-name');
    const sbRamBar = document.getElementById('sidebar-ram-bar');
    const sbRamTxt = document.getElementById('sidebar-ram-text');
    const sbAudioLbl = document.getElementById('sidebar-audio-label');
    const navDot = document.getElementById('nav-tampon-dot');

    if (sbGame) sbGame.innerText = gameName;
    if (sbRamBar) sbRamBar.style.width = `${pct}%`;
    if (sbRamTxt) sbRamTxt.innerText = ramStr;
    if (sbAudioLbl) {
      sbAudioLbl.innerText = st.process_loopback_ok ? t('sb_wasapi_active') : t('sb_standard_audio');
    }
    if (navDot) {
      navDot.classList.remove('stopped', 'error');
      if (st.status === 'error' || st.status === 'degraded') navDot.classList.add('error');
      else if (!st.is_running) navDot.classList.add('stopped');
    }

    // Bottom Studio Dock
    const dockDot = document.getElementById('dock-live-dot');
    const dockGame = document.getElementById('dock-game-name');
    const dockToggleLbl = document.getElementById('dock-toggle-label');
    const dockRam = document.getElementById('dock-ram-mb');
    const dockChGame = document.getElementById('dock-ch-game');
    const dockChDisc = document.getElementById('dock-ch-discord');

    if (dockDot) {
      dockDot.classList.remove('stopped', 'error');
      if (st.status === 'error' || st.status === 'degraded') dockDot.classList.add('error');
      else if (!st.is_running) dockDot.classList.add('stopped');
    }
    if (dockGame) dockGame.innerText = gameName;
    const dockToggleBtn = document.getElementById('dock-btn-toggle-buffer');
    if (dockToggleBtn) {
      dockToggleBtn.innerHTML = st.is_running
        ? `${SVG_ICONS.stop}<span id="dock-toggle-label">${escapeHtml(t('dock_stop'))}</span>`
        : `${SVG_ICONS.play}<span id="dock-toggle-label">${escapeHtml(t('dock_start'))}</span>`;
    } else if (dockToggleLbl) {
      dockToggleLbl.innerText = st.is_running ? t('dock_stop') : t('dock_start');
    }
    if (dockRam) dockRam.innerText = ramStr;
    if (dockChGame) dockChGame.classList.toggle('active', Boolean(st.is_running));
    if (dockChDisc) dockChDisc.classList.toggle('active', Boolean(st.process_loopback_ok));

    updateDockCodecBadge();

    // Tampon Center Cards
    const errBanner = document.getElementById('engine-error-banner');
    const errText = document.getElementById('engine-error-text');
    if (errBanner && errText) {
      if (st.last_error) {
        errBanner.style.display = 'flex';
        errText.innerText = st.last_error;
      } else {
        errBanner.style.display = 'none';
      }
    }

    const liveDot = document.getElementById('engine-live-dot');
    const ringText = document.getElementById('ring-status-text');
    const ringSub = document.getElementById('ring-status-sub');
    const btnToggle = document.getElementById('btn-hero-toggle-buffer');

    if (liveDot) {
      liveDot.classList.remove('stopped', 'error');
      if (st.status === 'error' || st.status === 'degraded') liveDot.classList.add('error');
      else if (!st.is_running) liveDot.classList.add('stopped');
    }

    if (ringText) {
      if (st.status === 'error' || st.status === 'degraded') {
        ringText.innerText = t('engine_error_status');
        ringText.style.color = 'var(--danger)';
      } else {
        ringText.innerText = st.is_running ? t('buffer_active_status') : t('buffer_stopped_status');
        ringText.style.color = st.is_running ? 'var(--success)' : 'var(--text-muted)';
      }
    }
    if (ringSub) {
      ringSub.innerText = st.is_running
        ? t('buffer_ready_sub', { sec: curSec, segs: st.segment_count || 0 })
        : t('buffer_paused_sub');
    }
    if (btnToggle) {
      btnToggle.innerHTML = st.is_running
        ? `${SVG_ICONS.stop}<span>${escapeHtml(t('btn_stop_buffer'))}</span>`
        : `${SVG_ICONS.play}<span>${escapeHtml(t('btn_start_buffer'))}</span>`;
    }

    const diagRam = document.getElementById('diag-ram-mb');
    const diagRamSec = document.getElementById('diag-ram-sec');
    const diagRamBar = document.getElementById('diag-ram-bar');
    const diagGame = document.getElementById('diag-game-name');
    const diagPid = document.getElementById('diag-game-pid');
    const diagEnc = document.getElementById('diag-encoder');
    const diagCap = document.getElementById('diag-capture-backend');
    const diagAudio = document.getElementById('diag-audio-mode');
    const audioPill = document.getElementById('audio-loopback-status-pill');

    if (diagRam) diagRam.innerText = ramStr;
    if (diagRamSec) diagRamSec.innerText = `${curSec} / ${maxSec} ${t('unit_sec')}`;
    if (diagRamBar) diagRamBar.style.width = `${pct}%`;
    if (diagGame) diagGame.innerText = gameName;
    if (diagPid) {
      diagPid.innerText = st.current_game_pid
        ? t('telemetry_pid_locked', { pid: st.current_game_pid })
        : t('telemetry_waiting_game');
    }
    if (diagEnc) diagEnc.innerText = (st.encoder || 'NVENC').toUpperCase();
    if (diagCap) {
      let srcTxt = st.source || (st.capture_backend || 'wgc').toUpperCase();
      if (srcTxt === 'Beklemede') srcTxt = t('status_idle');
      else if (srcTxt === 'Oyun Bekleniyor (Uyku Modu)') srcTxt = t('status_sleep_waiting');
      diagCap.innerText = srcTxt;
    }
    if (diagAudio && st.audio_mode_label) diagAudio.innerText = st.audio_mode_label;
    if (audioPill && st.audio_mode_label) audioPill.innerText = st.audio_mode_label;
  }

  async function pollDiagnostics() {
    const st = await Api.call('get_status');
    if (!st) return;
    applyStatusToUI(st);

    if (state.isRecordingKey && state.recordingTarget) {
      const currentCfg = await Api.call('get_config');
      if (currentCfg && currentCfg[state.recordingTarget] !== state.config[state.recordingTarget]) {
        state.config = currentCfg;
        applyConfigToUI(currentCfg);
        closeKeyRecordModal();
        showToast(t('toast_hotkey_assigned'), 'success');
      }
    }
  }

  // ---------------------------------------------------------------------------
  // 14. KEYBOARD SHORTCUTS
  // ---------------------------------------------------------------------------
  window.addEventListener('keydown', (e) => {
    if (['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName)) return;

    const video = document.getElementById('studio-video');
    if (!video || state.activeTab !== 'tab-oynatici') return;

    if (e.code === 'Space') {
      e.preventDefault();
      document.getElementById('ctrl-btn-play')?.click();
    } else if (e.code === 'ArrowLeft') {
      e.preventDefault();
      document.getElementById('ctrl-btn-back5')?.click();
    } else if (e.code === 'ArrowRight') {
      e.preventDefault();
      document.getElementById('ctrl-btn-fwd5')?.click();
    } else if (e.key === 'j' || e.key === 'J') {
      e.preventDefault();
      video.currentTime = Math.max(0, video.currentTime - 10);
    } else if (e.key === 'l' || e.key === 'L') {
      e.preventDefault();
      video.currentTime = Math.min(video.duration || 0, video.currentTime + 10);
    } else if (e.code === 'ArrowUp') {
      e.preventDefault();
      video.volume = Math.min(1, (video.volume || 1) + 0.05);
      const vs = document.getElementById('ctrl-vol-slider');
      if (vs) { vs.value = Math.round(video.volume * 100); syncFaderTrack(vs); }
    } else if (e.code === 'ArrowDown') {
      e.preventDefault();
      video.volume = Math.max(0, (video.volume || 1) - 0.05);
      const vs = document.getElementById('ctrl-vol-slider');
      if (vs) { vs.value = Math.round(video.volume * 100); syncFaderTrack(vs); }
    } else if (e.key === 'm' || e.key === 'M') {
      e.preventDefault();
      document.getElementById('ctrl-btn-mute')?.click();
    } else if (e.key === 'f' || e.key === 'F') {
      e.preventDefault();
      document.getElementById('ctrl-btn-fullscreen')?.click();
    } else if (e.key === ',') {
      e.preventDefault();
      document.getElementById('ctrl-btn-prevframe')?.click();
    } else if (e.key === '.') {
      e.preventDefault();
      document.getElementById('ctrl-btn-nextframe')?.click();
    } else if (e.key === 'i' || e.key === 'I') {
      e.preventDefault();
      document.getElementById('btn-set-trim-in')?.click();
    } else if (e.key === 'o' || e.key === 'O') {
      e.preventDefault();
      document.getElementById('btn-set-trim-out')?.click();
    }
  });

  // ---------------------------------------------------------------------------
  // 15. TOAST SYSTEM & FORMATTERS
  // ---------------------------------------------------------------------------
  function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast-msg${type === 'error' ? ' toast-error' : ''}`;
    const icon = type === 'success' ? SVG_ICONS.check : (type === 'error' ? SVG_ICONS.warn : SVG_ICONS.info);
    toast.innerHTML = `${icon}<span>${escapeHtml(message)}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(10px)';
      toast.style.transition = 'all 0.25s ease';
      setTimeout(() => toast.remove(), 250);
    }, 2800);
  }

  function formatDuration(sec) {
    if (!sec || isNaN(sec)) return '0:00';
    const s = Math.floor(sec);
    const m = Math.floor(s / 60);
    const rem = s % 60;
    return `${m}:${rem.toString().padStart(2, '0')}`;
  }

  function formatDurationPrecise(sec) {
    if (!sec || isNaN(sec)) return '00:00.0';
    const totalSec = Math.floor(sec);
    const m = Math.floor(totalSec / 60);
    const s = totalSec % 60;
    const ms = Math.floor((sec % 1) * 10);
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}.${ms}`;
  }

  function roundTo(num, dec = 1) {
    const factor = Math.pow(10, dec);
    return Math.round(num * factor) / factor;
  }

  function escapeHtml(str) {
    if (typeof str !== 'string') return '';
    return str.replace(/[&<>"']/g, function (m) {
      return ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
      })[m];
    });
  }

})();
