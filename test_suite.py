# -*- coding: utf-8 -*-
r"""
========================================================================================
Revs Clipper Studio v1.0 — Master Edition (V)
Isolated Automated Test Suite & Architecture Validator
========================================================================================
Runs 100% inside a temporary isolated directory (zero mutation of user data/library).
Validates:
  1. Real FFmpeg 4:3 (1280x960) -> 16:9 (1920x1080) zero-black-bar stretch (ffprobe + pixels)
  2. Real 4-track MP4 mux + Discord-muted lossless & amix+alimiter export + soft-limiter anti-clipping
  3. Active-game audio isolation (KNOWN_GAMES_MAP, sticky PID liveness, UI playback & cue gating)
  4. Instant F8 snapshot (<20ms target) + async background mux + 0.6s hotkey debounce
  5. Complete removal of Marker (F6) & zero fake clip synthesis
  6. HTTP 206 Partial Content Range streaming (/stream & /audio_track/*) + SSR OLED + __REVS_BOOT__
  7. Standard --health-check CLI returning status="healthy"
  8. DOM/API integrity (0 duplicate IDs, 100% ID/API match, 0 native popups, 0 raw UI emojis)
"""

import os
import re
import sys
import time
import json
import math
import tempfile
import subprocess
import urllib.parse
import urllib.request
import collections

import numpy as np

# Configure full isolation BEFORE importing main
_TMP_ROOT = tempfile.TemporaryDirectory(prefix="revs_clipper_test_")
os.environ["REVS_CLIPPER_DATA_DIR"] = os.path.join(_TMP_ROOT.name, "data")
os.environ["REVS_CLIPPER_LIBRARY_DIR"] = os.path.join(_TMP_ROOT.name, "library")
os.environ["REVS_DISABLE_HOTKEYS"] = "1"
os.environ["REVS_DISABLE_OSD"] = "1"
os.environ["REVS_SKIP_STARTER_CLIP"] = "1"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main  # noqa: E402
import wasapi_loopback as wloop  # noqa: E402


def _make_sine_stereo_pcm(freq_hz, duration_sec, amplitude=0.5, sample_rate=48000):
    n = int(round(duration_sec * sample_rate))
    t = np.arange(n, dtype=np.float32) / float(sample_rate)
    mono = (np.sin(2.0 * math.pi * freq_hz * t) * amplitude * 32767.0).astype(np.int16)
    stereo = np.column_stack((mono, mono))
    return stereo.tobytes()


def _decode_audio_mono_float(mp4_path):
    cmd = [
        main.FFMPEG_BIN, "-hide_banner", "-v", "error",
        "-i", mp4_path,
        "-map", "0:a:0",
        "-f", "s16le", "-ac", "1", "-ar", "48000",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, capture_output=True, timeout=10)
    assert proc.returncode == 0, f"Audio decode failed: {proc.stderr.decode(errors='ignore')}"
    return np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def _tone_magnitude(samples, target_hz, sample_rate=48000):
    if len(samples) == 0:
        return 0.0
    spec = np.abs(np.fft.rfft(samples))
    freqs = np.fft.rfftfreq(len(samples), d=1.0 / sample_rate)
    mask = np.abs(freqs - target_hz) <= 25.0
    return float(np.max(spec[mask])) if np.any(mask) else 0.0


def run_test_suite():
    print("\n" + "=" * 72)
    print(" >>> REVS CLIPPER STUDIO v1.0 — ISOLATED AUTOMATED TEST SUITE <<<")
    print("=" * 72)

    results = []
    httpd = None
    sample_ts_bytes = b""

    def record_pass(name, details=""):
        print(f" [PASS] {name} {details}")
        results.append((name, True, details))

    def record_fail(name, err):
        print(f" [FAIL] {name}: {err}")
        results.append((name, False, err))

    # -------------------------------------------------------------------------
    # TEST 1: Real FFmpeg 4:3 (1280x960) -> 16:9 (1920x1080) Zero-Black-Bar Stretch
    # -------------------------------------------------------------------------
    try:
        assert main.FFMPEG_BIN and os.path.isfile(main.FFMPEG_BIN), "FFmpeg not resolved"
        assert main.FFPROBE_BIN and os.path.isfile(main.FFPROBE_BIN), "FFprobe not resolved"

        vf, tw, th = main.build_video_filter(1280, 960, resolution="1080p", aspect_mode="stretch_16_9")
        assert (tw, th) == (1920, 1080), f"Expected 1920x1080, got {tw}x{th}"

        stretched_mp4 = os.path.join(_TMP_ROOT.name, "cs2_4_3_stretched.mp4")
        enc_args, chosen_enc = main.get_ffmpeg_encoder_params("auto", target_fps=60, bitrate_mbps=6)
        cmd = [
            main.FFMPEG_BIN, "-y", "-hide_banner", "-v", "error",
            "-f", "lavfi", "-i", "color=c=0x22CC44:s=1280x960:r=60:d=1.0",
            "-vf", vf,
            *enc_args,
            "-movflags", "+faststart",
            stretched_mp4,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        assert proc.returncode == 0, f"Stretch encode failed: {proc.stderr}"

        info = main.probe_media_info(stretched_mp4)
        vstreams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
        assert len(vstreams) == 1
        vs = vstreams[0]
        assert vs.get("width") == 1920 and vs.get("height") == 1080
        assert vs.get("sample_aspect_ratio") == "1:1"

        raw_frame = subprocess.run(
            [main.FFMPEG_BIN, "-hide_banner", "-v", "error", "-i", stretched_mp4, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"],
            capture_output=True,
            timeout=10,
        )
        assert raw_frame.returncode == 0
        img = np.frombuffer(raw_frame.stdout, dtype=np.uint8).reshape(1080, 1920, 3)
        left_g = float(img[:, :8, 1].mean())
        right_g = float(img[:, -8:, 1].mean())
        assert left_g > 140 and right_g > 140, f"Black bars detected! left={left_g}, right={right_g}"
        record_pass("4:3 -> 16:9 Stretched Zero-Black-Bar Verification", f"(1920x1080 SAR=1:1, enc={chosen_enc}, edgeG={left_g:.0f}/{right_g:.0f})")
    except Exception as e:
        record_fail("4:3 -> 16:9 Stretched Zero-Black-Bar Verification", str(e))

    # -------------------------------------------------------------------------
    # TEST 2: 4-Track MP4 Mux + Discord Mute Export + Soft Limiter (Anti-Clipping)
    # -------------------------------------------------------------------------
    multi_clip_id = "test_multitrack_clip"
    try:
        # Verify soft_limit_pcm smooth compression prevents hard flat clipping
        loud_pair = np.array([28000.0 + 28000.0, 26000.0 + 18000.0, 10000.0], dtype=np.float32)
        limited = main.soft_limit_pcm(loud_pair)
        assert int(limited[0]) < 32767 and int(limited[0]) > int(limited[1]), (
            f"soft_limit_pcm did not preserve smooth monotonic headroom: {limited}"
        )
        assert abs(int(limited[2]) - 10000) <= 2, "Signals below knee must remain transparent"

        enc_args, _ = main.get_ffmpeg_encoder_params("auto", target_fps=60, bitrate_mbps=4)
        ts_proc = subprocess.run(
            [
                main.FFMPEG_BIN, "-hide_banner", "-v", "error",
                "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=60:d=2.5",
                *enc_args,
                "-f", "mpegts", "-mpegts_flags", "+pat_pmt_at_frames+resend_headers", "pipe:1",
            ],
            capture_output=True,
            timeout=15,
        )
        assert ts_proc.returncode == 0 and len(ts_proc.stdout) > 4096
        sample_ts_bytes = ts_proc.stdout

        game_pcm = _make_sine_stereo_pcm(440.0, 2.5, amplitude=0.35)
        discord_pcm = _make_sine_stereo_pcm(1200.0, 2.5, amplitude=0.45)
        mic_pcm = _make_sine_stereo_pcm(2400.0, 2.5, amplitude=0.20)

        g_arr = np.frombuffer(game_pcm, dtype=np.int16).astype(np.float32)
        d_arr = np.frombuffer(discord_pcm, dtype=np.int16).astype(np.float32)
        m_arr = np.frombuffer(mic_pcm, dtype=np.int16).astype(np.float32)
        mix_pcm = main.soft_limit_pcm(g_arr + d_arr + m_arr).tobytes()

        multi_mp4 = os.path.join(main.CLIPS_DIR, "test_multitrack_clip.mp4")
        ok, mux_err = main.mux_multitrack_mp4(
            sample_ts_bytes,
            {"mix": mix_pcm, "game": game_pcm, "discord": discord_pcm, "mic": mic_pcm},
            multi_mp4,
        )
        assert ok, f"4-track mux failed: {mux_err}"

        info = main.probe_media_info(multi_mp4)
        astreams = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
        assert len(astreams) == 4
        titles = [s.get("tags", {}).get("title") or s.get("tags", {}).get("handler_name") for s in astreams]
        assert titles == ["Full Mix", "Game", "Discord", "Mic"], f"Unexpected titles: {titles}"

        main.library_mgr.add_clip({
            "id": multi_clip_id,
            "title": "CS2 Multi-Track Test",
            "game": "Counter-Strike 2",
            "filename": "test_multitrack_clip.mp4",
            "rel_path": "Clips/test_multitrack_clip.mp4",
            "full_path": multi_mp4,
            "thumb_rel_path": "",
            "thumb_full_path": "",
            "duration": 2.5,
            "size_mb": round(os.path.getsize(multi_mp4) / (1024 * 1024), 2),
            "resolution": "1280x720",
            "fps": 60,
            "created_at": int(time.time()),
            "favorite": False,
            "tags": ["cs2"],
            "is_trimmed": False,
            "audio_tracks": ["mix", "game", "discord", "mic"],
            "has_separate_discord": True,
        })

        mix_samples = _decode_audio_mono_float(multi_mp4)
        base_game_mag = _tone_magnitude(mix_samples, 440.0)
        base_disc_mag = _tone_magnitude(mix_samples, 1200.0)

        # Lossless single-track Game-only export
        exp_game = main.export_with_audio_mix(
            multi_clip_id, include_game=True, include_discord=False, include_mic=False, copy_clipboard=False
        )
        assert exp_game.get("success") and exp_game.get("lossless_audio") is True
        game_only = _decode_audio_mono_float(exp_game["path"])
        g_mag = _tone_magnitude(game_only, 440.0)
        d_mag = _tone_magnitude(game_only, 1200.0)
        assert g_mag > base_game_mag * 0.5 and d_mag < base_disc_mag * 0.02

        # Subset Game+Mic export (amix + alimiter=limit=0.92)
        exp_gm = main.export_with_audio_mix(
            multi_clip_id, include_game=True, include_discord=False, include_mic=True, copy_clipboard=False
        )
        assert exp_gm.get("success")
        gm_samples = _decode_audio_mono_float(exp_gm["path"])
        assert _tone_magnitude(gm_samples, 440.0) > base_game_mag * 0.5
        assert _tone_magnitude(gm_samples, 2400.0) > 500
        assert _tone_magnitude(gm_samples, 1200.0) < base_disc_mag * 0.02

        record_pass(
            "4-Track Mux + Discord Mute + Soft-Limiter & alimiter",
            f"(Discord {base_disc_mag:.0f}->{d_mag:.1f}, soft_limit={limited.tolist()})",
        )
    except Exception as e:
        record_fail("4-Track Mux + Discord Mute + Soft-Limiter & alimiter", str(e))

    # -------------------------------------------------------------------------
    # TEST 3: Active-Game Audio Isolation & UI Playback / Cue Gating
    # -------------------------------------------------------------------------
    try:
        assert main.DEFAULT_CONFIG.get("game_audio_source") == "active_game"
        for exe in ("cs2.exe", "bannerlord.exe", "projectzomboid64.exe", "gw2-64.exe"):
            assert exe in main.KNOWN_GAMES_MAP, f"Missing {exe} in KNOWN_GAMES_MAP"

        assert wloop.is_pid_alive(os.getpid()) is True
        assert wloop.is_pid_alive(9999999) is False

        ae = main.MultiTrackAudioEngine()
        loud_chunk = _make_sine_stereo_pcm(500.0, 0.05, amplitude=0.6)

        # Fallback mode + UI playback active -> MUST gate to silence (zero Clipper leak!)
        ae.game_capture_mode = "all_except_discord"
        ae.set_ui_playback_active(True)
        ae._on_game_chunk(time.monotonic(), loud_chunk)
        assert len(ae._game_buf) == 1 and ae._game_buf[-1][1] == b"\x00" * len(loud_chunk), (
            "UI playback audio was not gated to silence in fallback mode!"
        )

        # Fallback mode + audio cue active -> MUST gate to silence
        ae.set_ui_playback_active(False)
        ae.notify_audio_cue(0.5)
        ae._on_game_chunk(time.monotonic(), loud_chunk)
        assert ae._game_buf[-1][1] == b"\x00" * len(loud_chunk), "Audio cue was not gated!"

        # Active-game process-locked mode -> NEVER gates game audio even if UI is open
        ae.game_capture_mode = "active_game"
        ae.set_ui_playback_active(True)
        ae._on_game_chunk(time.monotonic(), loud_chunk)
        assert ae._game_buf[-1][1] == loud_chunk, "Active-game locked mode should keep pure game PCM"

        record_pass("Active-Game Audio Isolation & UI Playback Gating", "(sticky PID + active_game default + zero Clipper leak)")
    except Exception as e:
        record_fail("Active-Game Audio Isolation & UI Playback Gating", str(e))

    # -------------------------------------------------------------------------
    # TEST 4: Instant F8 Snapshot (<20ms target) + Async Mux + 0.6s Debounce
    # -------------------------------------------------------------------------
    try:
        assert not hasattr(main.ReplayBufferEngine, "_synthesize_direct_clip")
        empty_res = main.replay_engine.save_clip(duration_sec=15, game_name="Test", wait_for_finish=True)
        assert empty_res.get("success") is False and empty_res.get("error")

        # Seed RAM segment + audio into replay_engine and test instant async save_clip
        now_m = time.monotonic()
        with main.replay_engine._buffer_lock:
            main.replay_engine._segments.clear()
            main.replay_engine._segments.append((now_m - 2.5, now_m, sample_ts_bytes))
        main.replay_engine.audio_engine._append_chunk(
            main.replay_engine.audio_engine._game_buf,
            main.replay_engine.audio_engine._game_lock,
            now_m - 2.5,
            _make_sine_stereo_pcm(440.0, 2.5, amplitude=0.3),
        )

        t0 = time.perf_counter()
        async_res = main.replay_engine.save_clip(duration_sec=5, game_name="CS2_Instant", wait_for_finish=False)
        call_ms = (time.perf_counter() - t0) * 1000.0
        assert async_res.get("success") is True and async_res.get("pending") is True, f"Unexpected async_res: {async_res}"
        assert call_ms < 50.0, f"Instant F8 snapshot too slow: {call_ms:.2f}ms"

        # Wait up to 8s for background mux thread to add the clip to library
        cid = async_res["clip_id"]
        deadline = time.monotonic() + 8.0
        saved_clip = None
        while time.monotonic() < deadline:
            saved_clip = main.library_mgr.get_clip(cid)
            if saved_clip and os.path.exists(saved_clip["full_path"]):
                break
            time.sleep(0.1)
        assert saved_clip is not None and os.path.getsize(saved_clip["full_path"]) > 2048, "Background mux did not produce MP4"

        # Verify 0.6s hotkey debounce
        hm = main.GlobalHotkeyManager(auto_start=False)
        assert hm._should_trigger_clip_debounced(100.0) is True
        assert hm._should_trigger_clip_debounced(100.3) is False  # within 0.6s -> blocked
        assert hm._should_trigger_clip_debounced(100.65) is True  # after 0.6s -> allowed

        with main.replay_engine._buffer_lock:
            main.replay_engine._segments.clear()

        record_pass("Instant F8 Snapshot + Async Mux + 0.6s Debounce", f"(snapshot={call_ms:.2f}ms, async_mp4={saved_clip['size_mb']}MB)")
    except Exception as e:
        record_fail("Instant F8 Snapshot + Async Mux + 0.6s Debounce", str(e))

    # -------------------------------------------------------------------------
    # TEST 5: Complete Marker (F6) Removal
    # -------------------------------------------------------------------------
    try:
        assert "hotkey_bookmark" not in main.DEFAULT_CONFIG
        assert not hasattr(main.ReplayBufferEngine, "add_live_bookmark")
        assert not hasattr(main.ReplayBufferEngine, "extract_relative_bookmarks")
        assert not hasattr(main.AppApi, "add_bookmark")
        assert not hasattr(main.LibraryManager, "add_marker")
        record_pass("Complete Marker (F6) Feature Removal", "(zero backend bookmark/marker APIs)")
    except Exception as e:
        record_fail("Complete Marker (F6) Feature Removal", str(e))

    # -------------------------------------------------------------------------
    # TEST 6: HTTP 206 Range (/stream & /audio_track) + SSR OLED + __REVS_BOOT__
    # -------------------------------------------------------------------------
    try:
        main.config_mgr.set("theme", "oled")
        main.config_mgr.set("bg_style", "none")

        httpd, port = main.start_local_server(preferred_ports=[0])
        base_url = f"http://127.0.0.1:{port}"

        with urllib.request.urlopen(f"{base_url}/index.html", timeout=5) as resp:
            assert resp.status == 200
            html_body = resp.read().decode("utf-8")
            assert 'data-theme="oled"' in html_body
            assert 'data-bg-style="none"' in html_body
            assert "app_icon_oled.png" in html_body
            m = re.search(r"window\.__REVS_BOOT__\s*=\s*(\{.*?\});", html_body)
            assert m and json.loads(m.group(1))["config"]["theme"] == "oled"

        req_v = urllib.request.Request(f"{base_url}/stream/{urllib.parse.quote(multi_clip_id)}", headers={"Range": "bytes=0-1023"})
        with urllib.request.urlopen(req_v, timeout=5) as resp:
            assert resp.getcode() == 206 and len(resp.read()) == 1024

        for track in ("game", "discord", "mic"):
            req_a = urllib.request.Request(f"{base_url}/audio_track/{urllib.parse.quote(multi_clip_id)}/{track}", headers={"Range": "bytes=0-511"})
            with urllib.request.urlopen(req_a, timeout=8) as resp:
                assert resp.getcode() == 206 and len(resp.read()) == 512 and resp.headers.get("Content-Type") == "audio/mp4"

        record_pass("SSR OLED + __REVS_BOOT__ + HTTP 206 Range Streaming", f"(port={port}, /stream + /audio_track/*)")
    except Exception as e:
        record_fail("SSR OLED + __REVS_BOOT__ + HTTP 206 Range Streaming", str(e))
    finally:
        if httpd:
            try:
                httpd.shutdown()
                httpd.server_close()
            except Exception:
                pass

    # -------------------------------------------------------------------------
    # TEST 7: Standard --health-check CLI (status="healthy")
    # -------------------------------------------------------------------------
    try:
        t_start = time.perf_counter()
        hc_proc = subprocess.run(
            [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py"), "--health-check"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        assert hc_proc.returncode == 0, f"--health-check failed: {hc_proc.stderr}"
        hc = json.loads(hc_proc.stdout)
        assert hc["app_id"] == "revs_clipper_studio"
        assert hc["status"] == "healthy", f"Expected status='healthy', got {hc['status']}"
        assert hc["ffmpeg_ok"] is True
        record_pass(
            "CLI --health-check (Revs Hub Standard: healthy)",
            f"({elapsed_ms:.0f}ms, status={hc['status']}, enc={hc['encoder']}, cap={hc['capture_backend']}, loopback={hc['process_loopback_ok']})",
        )
    except Exception as e:
        record_fail("CLI --health-check (Revs Hub Standard: healthy)", str(e))

    # -------------------------------------------------------------------------
    # TEST 8: DOM, API, Zero Marker/Emoji/Duplicate ID & Zero Native Popup Integrity
    # -------------------------------------------------------------------------
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(base_dir, "web", "index.html"), "r", encoding="utf-8") as f:
            html_content = f.read()
        with open(os.path.join(base_dir, "web", "app.js"), "r", encoding="utf-8") as f:
            js_content = f.read()

        all_html_ids = re.findall(r'\bid=["\']([^"\']+)["\']', html_content)
        dup_ids = [i for i, cnt in collections.Counter(all_html_ids).items() if cnt > 1]
        assert len(dup_ids) == 0, f"Duplicate DOM IDs: {dup_ids}"

        html_id_set = set(all_html_ids)
        js_ids = set(re.findall(r"getElementById\(['\"]([^'\"]+)['\"]\)", js_content))
        missing_ids = sorted(i for i in js_ids if i not in html_id_set)
        assert len(missing_ids) == 0, f"Missing DOM IDs referenced in app.js: {missing_ids}"

        api_calls = set(re.findall(r"Api\.call\(['\"]([^'\"]+)['\"]", js_content))
        api_methods = {m for m in dir(main.AppApi()) if not m.startswith("_") and callable(getattr(main.AppApi(), m))}
        missing_methods = sorted(m for m in api_calls if m not in api_methods)
        assert len(missing_methods) == 0, f"Missing AppApi methods: {missing_methods}"

        # Marker UI completely removed
        for forbidden in ("ctrl-btn-bookmark", "timeline-markers-layer", "hotkey_bookmark", "trim-mute-mic-check"):
            assert forbidden not in html_content, f"Forbidden legacy element still in index.html: {forbidden}"
            assert forbidden not in js_content, f"Forbidden legacy reference still in app.js: {forbidden}"

        # Zero raw Windows emojis in UI HTML/JS
        with open(os.path.join(base_dir, "web", "i18n.js"), "r", encoding="utf-8") as f:
            i18n_content = f.read()
        emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u26A1\u2702\u23F1\u23F9\u25B6\u2B50\u26A0\u270F]")
        assert not emoji_re.search(html_content), f"Raw emoji found in index.html: {emoji_re.findall(html_content)[:5]}"
        assert not emoji_re.search(js_content), f"Raw emoji found in app.js: {emoji_re.findall(js_content)[:5]}"
        assert not emoji_re.search(i18n_content), f"Raw emoji found in i18n.js: {emoji_re.findall(i18n_content)[:5]}"

        # Zero native popups
        native_popups = re.findall(r"(?<![.\w])(alert|confirm|prompt)\s*\(", js_content)
        assert len(native_popups) == 0, f"Forbidden native popups: {native_popups}"
        assert "_booted" in js_content

        record_pass(
            "DOM, API, Zero Marker/Emoji/Popup Integrity",
            f"(0 dup IDs, {len(js_ids)} JS IDs OK, {len(api_calls)} AppApi OK, 0 emojis, 0 popups)",
        )
    except Exception as e:
        record_fail("DOM, API, Zero Marker/Emoji/Popup Integrity", str(e))

    # -------------------------------------------------------------------------
    # TEST 9: Revs Ecosystem i18n (ecosystem_prefs, LCID auto, SSR lang, OSD/Tray, i18n.js parity)
    # -------------------------------------------------------------------------
    orig_eco_path = main.ECOSYSTEM_PREFS_FILE
    orig_win_lcid = main._get_windows_ui_language_id
    try:
        assert main.DEFAULT_SETTINGS.get("language") == "auto"
        assert main.DEFAULT_CONFIG.get("language") == "auto"

        # 9a. Direct tr / en preference bypasses ecosystem_prefs & LCID
        assert main.resolve_effective_language("tr") == "tr"
        assert main.resolve_effective_language("en") == "en"

        # 9b. ecosystem_prefs.json priority when language == "auto"
        tmp_eco = os.path.join(_TMP_ROOT.name, "ecosystem_prefs.json")
        main.ECOSYSTEM_PREFS_FILE = tmp_eco
        with open(tmp_eco, "w", encoding="utf-8") as f:
            json.dump({"effective_language": "en"}, f)
        main._get_windows_ui_language_id = lambda: 0x041F  # Turkish LCID
        assert main.resolve_effective_language("auto") == "en", "ecosystem_prefs.json must take precedence over Windows LCID"

        with open(tmp_eco, "w", encoding="utf-8") as f:
            json.dump({"effective_language": "tr"}, f)
        main._get_windows_ui_language_id = lambda: 0x0409  # English LCID
        assert main.resolve_effective_language("auto") == "tr", "ecosystem_prefs.json 'tr' must take precedence over EN LCID"

        # 9c. Missing ecosystem_prefs.json falls back to Windows LCID (0x1F -> tr, else en)
        os.remove(tmp_eco)
        main._get_windows_ui_language_id = lambda: 0x041F  # tr-TR (primary 0x1F)
        assert main.resolve_effective_language("auto") == "tr"
        main._get_windows_ui_language_id = lambda: 0x0409  # en-US (primary 0x09)
        assert main.resolve_effective_language("auto") == "en"
        main._get_windows_ui_language_id = lambda: 0x0407  # de-DE (primary 0x07 -> en)
        assert main.resolve_effective_language("auto") == "en"

        # 9d. SSR <html lang="en"> + window.__REVS_BOOT__ language & effective_language
        main.config_mgr.set("language", "en")
        ssr_en = main.render_ssr_index_html().decode("utf-8")
        assert '<html lang="en"' in ssr_en, "SSR did not inject <html lang=\"en\">"
        m_boot = re.search(r"window\.__REVS_BOOT__\s*=\s*(\{.*?\});", ssr_en)
        assert m_boot, "window.__REVS_BOOT__ missing in SSR output"
        boot_obj = json.loads(m_boot.group(1))
        assert boot_obj.get("language") == "en" and boot_obj.get("effective_language") == "en"

        # 9e. Python-side bilingual OSD, system tray & audio mode strings in EN
        assert main.tr_py("osd_clip_saved_title") == "⚡ Clip Saved"
        assert main.tr_py("osd_clip_saved_sub", game="CS2") == "CS2 • Saving..."
        assert main.tr_py("osd_clip_empty_sub") == "Buffer is not ready yet"
        tray_en = main.get_tray_menu_labels()
        assert tray_en["open"] == "Open Revs Clipper Studio"
        assert tray_en["clip"] == "Capture Clip"
        assert tray_en["exit"] == "Exit"
        assert main.tr_py("audio_mode_multitrack") == "Multi-Track: Game + Discord + Mic"
        assert main.tr_py("audio_mode_multitrack", lang="tr") == "Çok Kanallı: Oyun + Discord + Mik"
        assert set(main.PY_I18N["tr"].keys()) == set(main.PY_I18N["en"].keys()), "PY_I18N tr/en key mismatch"

        # 9f. web/i18n.js 100% TR/EN key parity + all data-i18n keys in index.html exist in DICT
        base_dir = os.path.dirname(os.path.abspath(__file__))
        node_check = subprocess.run(
            [
                "node", "-e",
                (
                    "const m = require('./web/i18n.js');"
                    "const trK = Object.keys(m.DICT.tr).sort();"
                    "const enK = Object.keys(m.DICT.en).sort();"
                    "const onlyTr = trK.filter(k => !Object.prototype.hasOwnProperty.call(m.DICT.en, k));"
                    "const onlyEn = enK.filter(k => !Object.prototype.hasOwnProperty.call(m.DICT.tr, k));"
                    "console.log(JSON.stringify({trCount: trK.length, enCount: enK.length, onlyTr, onlyEn, keys: trK}));"
                ),
            ],
            cwd=base_dir,
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert node_check.returncode == 0, f"Node i18n check failed: {node_check.stderr}"
        i18n_info = json.loads(node_check.stdout)
        assert i18n_info["onlyTr"] == [] and i18n_info["onlyEn"] == [], f"i18n.js key mismatch: {i18n_info}"
        assert i18n_info["trCount"] >= 100, f"Too few i18n keys: {i18n_info['trCount']}"

        html_i18n_keys = set(
            re.findall(r'data-i18n(?:-(?:html|placeholder|title|aria))?="([^"]+)"', html_content)
        )
        dict_key_set = set(i18n_info["keys"])
        missing_i18n_keys = sorted(k for k in html_i18n_keys if k not in dict_key_set)
        assert missing_i18n_keys == [], f"Missing data-i18n keys in web/i18n.js: {missing_i18n_keys}"

        record_pass(
            "Revs Ecosystem i18n (ecosystem_prefs, LCID, SSR lang, OSD/Tray, i18n.js parity)",
            f"({i18n_info['trCount']} TR/EN keys 100% matched, {len(html_i18n_keys)} HTML keys OK)",
        )
    except Exception as e:
        record_fail("Revs Ecosystem i18n (ecosystem_prefs, LCID, SSR lang, OSD/Tray, i18n.js parity)", str(e))
    finally:
        main.ECOSYSTEM_PREFS_FILE = orig_eco_path
        main._get_windows_ui_language_id = orig_win_lcid
        main.config_mgr.set("language", "auto")

    print("\n" + "=" * 72)
    passed = sum(1 for _, ok, _ in results if ok)
    failed = sum(1 for _, ok, _ in results if not ok)
    print(f" Total: {len(results)} | Passed: {passed} | Failed: {failed}")
    print("=" * 72)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    rc = run_test_suite()
    try:
        _TMP_ROOT.cleanup()
    except Exception:
        pass
    sys.exit(rc)
