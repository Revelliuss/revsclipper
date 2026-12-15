# -*- coding: utf-8 -*-
"""
========================================================================================
Revs Clipper Studio v1.0 — Master Edition (V)
Ecosystem: Revs Media Studio (R) - Revs Novel Studio (E) - Revs Clipper Studio (V)
High-Performance In-Memory Zero-FPS-Drop Game Clipper, 4:3 Stretched Capture,
Windows 11 WASAPI Process Loopback Multi-Track Audio & Studio Trimmer
Frameless 120 FPS Desktop Shell (PyWebView + Edge WebView2)
========================================================================================
"""

import os
import re
import sys
import time
import json
import math
import shutil
import socket
import ctypes
import threading
import subprocess
import collections
import tempfile
import queue
import urllib.parse
from pathlib import Path
from ctypes import wintypes
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

_IS_HEALTH_CHECK = "--health-check" in sys.argv

# Optional high-performance capture packages (defer heavy unused imports during --health-check)
sc = None
np = None
if not _IS_HEALTH_CHECK:
    try:
        import soundcard as sc
    except Exception:
        sc = None
    try:
        import numpy as np
    except Exception:
        np = None

try:
    import mss
except Exception:
    mss = None

try:
    from windows_capture import WindowsCapture, Frame, InternalCaptureControl
except Exception:
    WindowsCapture = None

try:
    import wasapi_loopback as wloop
except Exception:
    wloop = None

APP_ID = "revs_clipper_studio"
APP_NAME = "Revs Clipper Studio"
APP_VERSION = "1.0.1"

THEME_BG_COLORS = {
    "purple": "#0C0A14",
    "cyan": "#081018",
    "oled": "#000000",
    "emerald": "#06120E",
    "crimson": "#140508",
    "sakura": "#150614",
    "blue": "#060B19",
    "amber": "#140B03",
}

AUDIO_SAMPLE_RATE = 48000
AUDIO_CHANNELS = 2
AUDIO_BYTES_PER_FRAME = 4  # 16-bit stereo = 4 bytes/sample-frame
AUDIO_BYTES_PER_SEC = AUDIO_SAMPLE_RATE * AUDIO_BYTES_PER_FRAME  # 192000

TRACK_INDEX_MAP = {
    "mix": 0,
    "game": 1,
    "discord": 2,
    "mic": 3,
}


def ensure_interactive_desktop():
    """Attach calling thread to interactive input desktop if running in sandbox/service."""
    if sys.platform != "win32":
        return
    try:
        user32 = ctypes.windll.user32
        input_desk = user32.OpenInputDesktop(0, False, 0x01FF)
        if input_desk:
            user32.SetThreadDesktop(input_desk)
    except Exception:
        pass


# -----------------------------------------------------------------------------
# 1. PLATFORM DEFINITIONS & SUBPROCESS PROTECTION (WIN_NO_WINDOW)
# -----------------------------------------------------------------------------
WIN_NO_WINDOW = 0x08000000
_ACTIVE_SUBPROCESSES = set()
_SUBPROCESS_LOCK = threading.Lock()
_APP_SHUTTING_DOWN = threading.Event()
_MAIN_WINDOW = None


def silent_run(cmd, check=False, timeout=None, capture_output=True, text=True):
    """Run subprocess silently without any black console popup."""
    kwargs = {
        "creationflags": WIN_NO_WINDOW if sys.platform == "win32" else 0,
        "capture_output": capture_output,
        "text": text,
        "timeout": timeout,
    }
    try:
        proc = subprocess.run(cmd, **kwargs)
        if check and proc.returncode != 0:
            return proc
        return proc
    except Exception as e:
        if not _IS_HEALTH_CHECK:
            print(f"[silent_run Error] {cmd}: {e}")
        return None


def silent_popen(cmd, stdin=None, stdout=None, stderr=None):
    """Spawn subprocess silently and register to _ACTIVE_SUBPROCESSES."""
    if stdin is None:
        stdin = subprocess.DEVNULL
    if stdout is None:
        stdout = subprocess.DEVNULL
    if stderr is None:
        stderr = subprocess.DEVNULL

    proc = subprocess.Popen(
        cmd,
        stdin=stdin,
        stdout=stdout,
        stderr=stderr,
        creationflags=WIN_NO_WINDOW if sys.platform == "win32" else 0,
    )
    with _SUBPROCESS_LOCK:
        _ACTIVE_SUBPROCESSES.add(proc)
    return proc


def _unregister_subprocess(proc):
    if proc is None:
        return
    with _SUBPROCESS_LOCK:
        _ACTIVE_SUBPROCESSES.discard(proc)


def force_app_shutdown():
    """Clean up all active subprocesses, hotkeys, server and exit within 250ms."""
    global _MAIN_WINDOW
    if _APP_SHUTTING_DOWN.is_set():
        return
    _APP_SHUTTING_DOWN.set()

    def _watchdog():
        time.sleep(0.25)
        os._exit(0)

    threading.Thread(target=_watchdog, daemon=True).start()

    try:
        if "replay_engine" in globals() and replay_engine is not None:
            replay_engine.stop()
    except Exception:
        pass

    with _SUBPROCESS_LOCK:
        for p in list(_ACTIVE_SUBPROCESSES):
            try:
                p.kill()
            except Exception:
                pass
        _ACTIVE_SUBPROCESSES.clear()

    try:
        if _MAIN_WINDOW:
            _MAIN_WINDOW.destroy()
    except Exception:
        pass
    try:
        import webview
        for w in list(getattr(webview, "windows", [])):
            try:
                w.destroy()
            except Exception:
                pass
    except Exception:
        pass

    os._exit(0)


# -----------------------------------------------------------------------------
# 2. REVS ECOSYSTEM PATHS & TEST ISOLATION
# -----------------------------------------------------------------------------
USER_PROFILE = os.environ.get("USERPROFILE", os.path.expanduser("~"))
PROGRAM_DATA = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
SHARED_BIN_DIR = r"C:\Program Files\Revs\Shared\bin"
INSTALLED_APP_DIR = r"C:\Program Files\Revs\Revs_Clipper_Studio"
REVS_MANIFEST_DIR = os.path.join(PROGRAM_DATA, "Revs", "installed")
REVS_MANIFEST_FILE = os.path.join(REVS_MANIFEST_DIR, "revs_clipper_studio.json")
ECOSYSTEM_PREFS_FILE = os.environ.get("REVS_ECOSYSTEM_PREFS_FILE") or os.path.join(
    PROGRAM_DATA, "Revs", "ecosystem_prefs.json"
)


def _default_data_dir():
    env_dir = os.environ.get("REVS_CLIPPER_DATA_DIR")
    if env_dir:
        return os.path.abspath(env_dir)
    return os.path.join(PROGRAM_DATA, "Revs", "ClipperStudio")


def _is_installed_mode():
    if os.environ.get("REVS_INSTALLED") == "1":
        return True
    try:
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        if os.path.exists(os.path.join(exe_dir, "installed_mode.flag")):
            return True
    except Exception:
        pass
    return bool(getattr(sys, "frozen", False))


def _default_library_dir():
    env_dir = os.environ.get("REVS_CLIPPER_LIBRARY_DIR")
    if env_dir:
        return os.path.abspath(env_dir)
    if _is_installed_mode():
        revs_lib = r"C:\Revs_Library\Clips"
        try:
            os.makedirs(revs_lib, exist_ok=True)
            return revs_lib
        except Exception:
            pass
    return os.path.join(USER_PROFILE, "Revs_Clipper_Library")


APP_SYS_DIR = _default_data_dir()
LIBRARY_DIR = _default_library_dir()
CLIPS_DIR = os.path.join(LIBRARY_DIR, "Clips")
EXPORTS_DIR = os.path.join(LIBRARY_DIR, "Exports")
SCREENSHOTS_DIR = os.path.join(LIBRARY_DIR, "Screenshots")
THUMBNAILS_DIR = os.path.join(LIBRARY_DIR, "Thumbnails")
AUDIO_CACHE_DIR = os.path.join(APP_SYS_DIR, "audio_cache")
INDEX_FILE = os.path.join(LIBRARY_DIR, "clips_index.json")
CONFIG_FILE = os.path.join(APP_SYS_DIR, "config.json")
INSTANCE_LOCK_FILE = os.path.join(APP_SYS_DIR, "clipper_instance.lock")


def _ensure_directories():
    for d in [
        APP_SYS_DIR,
        AUDIO_CACHE_DIR,
        LIBRARY_DIR,
        CLIPS_DIR,
        EXPORTS_DIR,
        SCREENSHOTS_DIR,
        THUMBNAILS_DIR,
    ]:
        try:
            os.makedirs(d, exist_ok=True)
        except Exception:
            pass


_ensure_directories()


def configure_paths(data_dir=None, library_dir=None, reload_managers=True, ecosystem_prefs_file=None):
    """Redirect all data/library paths dynamically (used for isolated tests & dev sandboxing)."""
    global APP_SYS_DIR, LIBRARY_DIR, CLIPS_DIR, EXPORTS_DIR, SCREENSHOTS_DIR
    global THUMBNAILS_DIR, AUDIO_CACHE_DIR, INDEX_FILE, CONFIG_FILE, INSTANCE_LOCK_FILE
    global ECOSYSTEM_PREFS_FILE

    if data_dir is not None:
        APP_SYS_DIR = os.path.abspath(data_dir)
    if library_dir is not None:
        LIBRARY_DIR = os.path.abspath(library_dir)
    if ecosystem_prefs_file is not None:
        ECOSYSTEM_PREFS_FILE = os.path.abspath(ecosystem_prefs_file)

    CLIPS_DIR = os.path.join(LIBRARY_DIR, "Clips")
    EXPORTS_DIR = os.path.join(LIBRARY_DIR, "Exports")
    SCREENSHOTS_DIR = os.path.join(LIBRARY_DIR, "Screenshots")
    THUMBNAILS_DIR = os.path.join(LIBRARY_DIR, "Thumbnails")
    AUDIO_CACHE_DIR = os.path.join(APP_SYS_DIR, "audio_cache")
    INDEX_FILE = os.path.join(LIBRARY_DIR, "clips_index.json")
    CONFIG_FILE = os.path.join(APP_SYS_DIR, "config.json")
    INSTANCE_LOCK_FILE = os.path.join(APP_SYS_DIR, "clipper_instance.lock")

    _ensure_directories()

    if reload_managers:
        if "config_mgr" in globals() and config_mgr is not None:
            config_mgr.path = CONFIG_FILE
            config_mgr.data = dict(DEFAULT_CONFIG)
            config_mgr.load()
        if "library_mgr" in globals() and library_mgr is not None:
            library_mgr.index_file = INDEX_FILE
            library_mgr.clips = []
            library_mgr.load_index()


def get_resource_dir():
    """Return runtime resource root (PyInstaller _MEIPASS or source dir)."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass and os.path.isdir(meipass):
        return meipass
    return os.path.dirname(os.path.abspath(__file__))


def setup_ssl_certificate():
    """Copy certifi bundle to ProgramData to avoid non-ASCII user path SSL crashes."""
    try:
        import certifi
        source_ca = certifi.where()
        dest_ca = os.path.join(APP_SYS_DIR, "cacert.pem")
        if os.path.exists(source_ca):
            shutil.copy2(source_ca, dest_ca)
            os.environ["SSL_CERT_FILE"] = dest_ca
            os.environ["REQUESTS_CA_BUNDLE"] = dest_ca
    except Exception:
        pass


if not _IS_HEALTH_CHECK:
    setup_ssl_certificate()


# -----------------------------------------------------------------------------
# 3. SHARED FFMPEG / FFPROBE RESOLVER
# -----------------------------------------------------------------------------
def resolve_ffmpeg_binaries():
    """Resolve ffmpeg & ffprobe: first C:\\Program Files\\Revs\\Shared\\bin, then PATH."""
    shared_ffmpeg = os.path.join(SHARED_BIN_DIR, "ffmpeg.exe")
    shared_ffprobe = os.path.join(SHARED_BIN_DIR, "ffprobe.exe")

    ffmpeg_path = shared_ffmpeg if os.path.isfile(shared_ffmpeg) else shutil.which("ffmpeg")
    ffprobe_path = shared_ffprobe if os.path.isfile(shared_ffprobe) else shutil.which("ffprobe")
    return ffmpeg_path, ffprobe_path


FFMPEG_BIN, FFPROBE_BIN = resolve_ffmpeg_binaries()


def probe_media_info(file_path):
    """Run ffprobe to return width, height, sar, duration, and audio streams."""
    if not FFPROBE_BIN or not os.path.exists(file_path):
        return {}
    cmd = [
        FFPROBE_BIN,
        "-v", "error",
        "-show_entries", "format=duration:stream=index,codec_type,codec_name,width,height,sample_aspect_ratio,r_frame_rate:stream_tags=title,handler_name",
        "-of", "json",
        file_path,
    ]
    proc = silent_run(cmd, timeout=8)
    if not proc or proc.returncode != 0 or not proc.stdout:
        return {}
    try:
        return json.loads(proc.stdout)
    except Exception:
        return {}


# -----------------------------------------------------------------------------
# 4. ICON GENERATION (V ICON — REVS TRILOGY)
# -----------------------------------------------------------------------------
def ensure_app_icons(base_dir=None):
    """Ensure all 8 themed 'V' icons + ICO are present using generate_all_icons."""
    if getattr(sys, "frozen", False):
        return
    if base_dir is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    try:
        from icon_generator import generate_all_icons
        generate_all_icons(base_dir, skip_if_exists=True)
    except Exception as e:
        if not _IS_HEALTH_CHECK:
            print(f"[Icon Warning] Icon generation check: {e}")


if not _IS_HEALTH_CHECK:
    ensure_app_icons()


# -----------------------------------------------------------------------------
# 5. CONFIGURATION MANAGER
# -----------------------------------------------------------------------------
DEFAULT_CONFIG = {
    "language": "auto",                     # auto, tr, en (Revs Ecosystem standard)
    "theme": "purple",                      # purple, cyan, oled, emerald, crimson, sakura, blue, amber
    "bg_style": "aurora",                   # aurora, grid, hologram, none
    "default_clip_seconds": 30,             # 15, 30, 45, 60, 120
    "max_buffer_seconds": 120,              # Max ring buffer length in RAM (strictly 120s max)
    "hw_encoder": "auto",                   # auto, nvenc, qsv, amf, cpu
    "resolution": "1080p",                  # 1080p, 720p, native
    "aspect_mode": "stretch_16_9",          # stretch_16_9 (0px black bars for 4:3 CS2), original
    "fps": 60,                              # 30, 60, 120
    "bitrate_mbps": 15,                     # 15, 25, 35
    "only_record_in_game": False,           # Only capture when game is focused
    "storage_quota_gb": 50,                 # 20, 50, 100, 0 (unlimited)
    "audio_cue_enabled": True,              # Play sound on clip saved
    "audio_cue_volume": 80,                 # 0-100
    "game_audio_source": "active_game",     # active_game (process-locked zero leak), all_except_discord
    "game_audio_volume": 100,               # 0-100
    "discord_audio_volume": 100,            # 0-100
    "mic_audio_volume": 100,                # 0-100
    "mic_enabled": True,                    # Toggle microphone capture
    "audio_input_device": "auto",           # auto or specific device name
    # Hotkeys
    "hotkey_clip_default": "F8",
    "hotkey_clip_15s": "F7",
    "hotkey_clip_30s": "F9",
    "hotkey_clip_60s": "F10",
    "hotkey_screenshot": "F11",
    "hotkey_mic_toggle": "Alt+M",
}
DEFAULT_SETTINGS = DEFAULT_CONFIG


# -----------------------------------------------------------------------------
# 5B. REVS ECOSYSTEM COMMON LANGUAGE RESOLVER & PYTHON BILINGUAL STRINGS (TR/EN)
# -----------------------------------------------------------------------------
def _get_windows_ui_language_id():
    """Return Windows GetUserDefaultUILanguage() LCID (0 on non-Windows/error)."""
    if sys.platform != "win32":
        return 0
    try:
        return int(ctypes.windll.kernel32.GetUserDefaultUILanguage())
    except Exception:
        return 0


def resolve_effective_language(lang_pref=None):
    """Resolve effective UI language ('tr' or 'en') per Revs Ecosystem standard.

    Priority when lang_pref == 'auto':
      1. ECOSYSTEM_PREFS_FILE -> effective_language (shared across R-E-V apps)
      2. Windows GetUserDefaultUILanguage() -> primary language 0x1F == 'tr', else 'en'
    """
    if lang_pref is None:
        if "config_mgr" in globals() and config_mgr is not None:
            lang_pref = config_mgr.get("language", "auto")
        else:
            lang_pref = "auto"

    pref = str(lang_pref or "auto").strip().lower()
    if pref in ("tr", "en"):
        return pref

    # 1. Shared Revs Ecosystem preference file
    try:
        prefs_path = ECOSYSTEM_PREFS_FILE
        if prefs_path and os.path.isfile(prefs_path):
            with open(prefs_path, "r", encoding="utf-8") as f:
                eco_data = json.load(f)
            if isinstance(eco_data, dict):
                eco_eff = str(eco_data.get("effective_language") or "").strip().lower()
                if eco_eff in ("tr", "en"):
                    return eco_eff
                eco_lang = str(eco_data.get("language") or "").strip().lower()
                if eco_lang in ("tr", "en"):
                    return eco_lang
    except Exception:
        pass

    # 2. Windows UI Language (primary language ID = LCID & 0x3FF; Turkish = 0x1F)
    lcid = _get_windows_ui_language_id()
    if (int(lcid) & 0x3FF) == 0x1F:
        return "tr"
    return "en"


PY_I18N = {
    "tr": {
        "osd_clip_saved_title": "⚡ Klip Alındı",
        "osd_clip_saved_sub": "{game} • Kaydediliyor...",
        "osd_clip_failed_title": "Klip Alınamadı",
        "osd_clip_empty_sub": "Tampon bellekte henüz kayıt yok",
        "osd_clip_error_title": "Klip Kayıt Hatası",
        "osd_screenshot_title": "Ekran Görüntüsü Alındı",
        "osd_screenshot_sub": "{game} • Panoya Kopyalandı",
        "osd_mic_title": "Mikrofon: {state}",
        "osd_mic_sub": "Kayıt Ses Kanalı Güncellendi",
        "state_on": "Açık",
        "state_off": "Kapalı",
        "tray_open": "Revs Clipper Studio'yu Aç",
        "tray_clip": "Klip Al",
        "tray_exit": "Çıkış",
        "dialog_select_folder": "Klasör Seç",
        "dialog_select_library": "Kütüphane Klasörünü Seç",
        "audio_mode_multitrack": "Çok Kanallı: Oyun + Discord + Mik",
        "audio_mode_standard": "Standart: Sistem + Mik",
        "audio_mode_game_locked": "Oyun Kilitli ({game}) + Discord + Mik",
        "audio_mode_system_no_discord": "Çok Kanallı: Sistem (Discord Hariç) + Discord + Mik",
        "err_buffer_empty": "Tampon bellekte henüz kayıtlı video segmenti yok (Tampon kapalı veya yakalama başlamadı).",
        "err_clip_mux": "Klip mux hatası: {err}",
        "err_loopback_fallback": "Process Loopback yedek moda geçti: {detail}",
        "err_loopback_start": "Process Loopback başlatılamadı: {detail}",
        "default_game_name": "Oyun",
    },
    "en": {
        "osd_clip_saved_title": "⚡ Clip Saved",
        "osd_clip_saved_sub": "{game} • Saving...",
        "osd_clip_failed_title": "Clip Failed",
        "osd_clip_empty_sub": "Buffer is not ready yet",
        "osd_clip_error_title": "Clip Save Error",
        "osd_screenshot_title": "Screenshot Captured",
        "osd_screenshot_sub": "{game} • Copied to Clipboard",
        "osd_mic_title": "Microphone: {state}",
        "osd_mic_sub": "Recording Audio Track Updated",
        "state_on": "On",
        "state_off": "Off",
        "tray_open": "Open Revs Clipper Studio",
        "tray_clip": "Capture Clip",
        "tray_exit": "Exit",
        "dialog_select_folder": "Select Folder",
        "dialog_select_library": "Select Library Folder",
        "audio_mode_multitrack": "Multi-Track: Game + Discord + Mic",
        "audio_mode_standard": "Standard: System + Mic",
        "audio_mode_game_locked": "Game Locked ({game}) + Discord + Mic",
        "audio_mode_system_no_discord": "Multi-Track: System (No Discord) + Discord + Mic",
        "err_buffer_empty": "No video segments buffered yet (Buffer stopped or capture not started).",
        "err_clip_mux": "Clip mux error: {err}",
        "err_loopback_fallback": "Process Loopback fell back to standard mode: {detail}",
        "err_loopback_start": "Process Loopback failed to start: {detail}",
        "default_game_name": "Game",
    },
}


def tr_py(key, lang=None, **kwargs):
    """Return localized Python-side string for OSD, system tray, audio mode, or dialogs."""
    eff = lang if lang in ("tr", "en") else resolve_effective_language()
    table = PY_I18N.get(eff, PY_I18N["en"])
    template = table.get(key, PY_I18N["en"].get(key, key))
    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template


def get_tray_menu_labels(lang=None):
    """Return localized system tray menu labels."""
    return {
        "open": tr_py("tray_open", lang=lang),
        "clip": tr_py("tray_clip", lang=lang),
        "exit": tr_py("tray_exit", lang=lang),
    }


class ConfigManager:
    def __init__(self, path=CONFIG_FILE):
        self.path = path
        self.data = dict(DEFAULT_CONFIG)
        self.load()

    def load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    if isinstance(saved, dict):
                        self.data.update(saved)
            except Exception as e:
                if not _IS_HEALTH_CHECK:
                    print(f"[Config] Error reading config: {e}")
        else:
            if not _IS_HEALTH_CHECK:
                self.save()

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            if not _IS_HEALTH_CHECK:
                print(f"[Config] Error writing config: {e}")

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
        self.save()

    def update(self, new_data):
        if isinstance(new_data, dict):
            self.data.update(new_data)
            self.save()


config_mgr = ConfigManager()


# -----------------------------------------------------------------------------
# 6. HARDWARE ENCODER DETECTOR (REAL STARTUP TEST) & 4:3 STRETCH FILTERS
# -----------------------------------------------------------------------------
_ENCODER_CACHE = {"detected": False, "best": "cpu", "available": {}, "ddagrab_compiled": False}


def _build_raw_encoder_args(encoder_choice, target_fps=60, bitrate_mbps=15):
    b_arg = f"{max(2, int(bitrate_mbps))}M"
    gop_size = str(max(30, int(target_fps)))

    if encoder_choice == "nvenc":
        return [
            "-c:v", "h264_nvenc",
            "-preset", "p1",
            "-tune", "ll",
            "-rc", "cbr",
            "-b:v", b_arg,
            "-g", gop_size,
            "-bf", "0",
            "-pix_fmt", "yuv420p",
        ]
    elif encoder_choice == "qsv":
        return [
            "-c:v", "h264_qsv",
            "-preset", "veryfast",
            "-b:v", b_arg,
            "-g", gop_size,
            "-bf", "0",
            "-pix_fmt", "yuv420p",
        ]
    elif encoder_choice == "amf":
        return [
            "-c:v", "h264_amf",
            "-usage", "ultralowlatency",
            "-quality", "speed",
            "-rc", "cbr",
            "-b:v", b_arg,
            "-g", gop_size,
            "-bf", "0",
            "-pix_fmt", "yuv420p",
        ]
    else:
        return [
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-tune", "zerolatency",
            "-b:v", b_arg,
            "-g", gop_size,
            "-bf", "0",
            "-pix_fmt", "yuv420p",
        ]


def test_encoder_works(encoder_choice):
    """Run a real tiny 0.1s FFmpeg encode test to verify the encoder actually initializes on this GPU."""
    if not FFMPEG_BIN:
        return False
    args = _build_raw_encoder_args(encoder_choice, target_fps=30, bitrate_mbps=4)
    cmd = [
        FFMPEG_BIN, "-hide_banner", "-v", "error",
        "-f", "lavfi", "-i", "color=c=black:s=256x144:r=30:d=0.1",
        *args,
        "-f", "null", "-",
    ]
    proc = silent_run(cmd, timeout=5)
    return bool(proc and proc.returncode == 0)


def detect_best_hw_encoder(force=False):
    """Detect and real-test GPU hardware encoders: nvenc > qsv > amf > cpu."""
    if _ENCODER_CACHE["detected"] and not force:
        return _ENCODER_CACHE["best"], dict(_ENCODER_CACHE["available"])

    if not FFMPEG_BIN:
        avail = {"nvenc": False, "qsv": False, "amf": False, "cpu": False}
        _ENCODER_CACHE.update({"detected": True, "best": "none", "available": avail})
        return "none", avail

    proc = silent_run([FFMPEG_BIN, "-hide_banner", "-encoders"], timeout=4)
    output = proc.stdout if proc and proc.stdout else ""

    compiled = {
        "nvenc": "h264_nvenc" in output,
        "qsv": "h264_qsv" in output,
        "amf": "h264_amf" in output,
        "cpu": "libx264" in output,
    }

    verified = {"nvenc": False, "qsv": False, "amf": False, "cpu": compiled["cpu"]}
    best = "cpu" if compiled["cpu"] else "none"

    for cand in ("nvenc", "qsv", "amf"):
        if compiled[cand]:
            if test_encoder_works(cand):
                verified[cand] = True
                best = cand
                break

    if best == "cpu" and compiled["cpu"]:
        verified["cpu"] = test_encoder_works("cpu")
        if not verified["cpu"]:
            best = "none"

    # Also check whether ddagrab filter is compiled into FFmpeg
    fproc = silent_run([FFMPEG_BIN, "-hide_banner", "-filters"], timeout=4)
    fout = fproc.stdout if fproc and fproc.stdout else ""
    ddagrab_compiled = "ddagrab" in fout

    _ENCODER_CACHE.update({
        "detected": True,
        "best": best,
        "available": verified,
        "ddagrab_compiled": ddagrab_compiled,
    })
    if not _IS_HEALTH_CHECK:
        print(f"[HW Encoder Detector] Verified: {verified} -> Selected Best: {best} (ddagrab_filter={ddagrab_compiled})")
    return best, verified


def get_ffmpeg_encoder_params(encoder_choice=None, target_fps=60, bitrate_mbps=None):
    """Return clean, low-latency, conflict-free FFmpeg encoder args with verified fallback."""
    best, verified = detect_best_hw_encoder()

    if not encoder_choice or encoder_choice == "auto":
        chosen = best
    elif encoder_choice in ("nvenc", "qsv", "amf", "cpu"):
        if verified.get(encoder_choice):
            chosen = encoder_choice
        elif test_encoder_works(encoder_choice):
            _ENCODER_CACHE["available"][encoder_choice] = True
            chosen = encoder_choice
        else:
            chosen = best
    else:
        chosen = best

    if chosen == "none":
        chosen = "cpu"

    if bitrate_mbps is None:
        bitrate_mbps = config_mgr.get("bitrate_mbps", 15)

    return _build_raw_encoder_args(chosen, target_fps=target_fps, bitrate_mbps=bitrate_mbps), chosen


def compute_target_dimensions(src_w, src_h, resolution="1080p", aspect_mode="stretch_16_9"):
    """Compute even target (width, height) for output video."""
    src_w = max(2, int(src_w))
    src_h = max(2, int(src_h))

    if resolution == "720p":
        return 1280, 720
    if resolution == "1080p":
        return 1920, 1080

    # Native resolution mode
    if aspect_mode == "stretch_16_9":
        ratio = src_w / float(src_h)
        if ratio < 1.70:
            # 4:3 or 5:4 stretched to 16:9 at native height (e.g. 1440x1080 -> 1920x1080)
            target_h = src_h - (src_h % 2)
            target_w = int(round(target_h * 16.0 / 9.0))
            target_w -= target_w % 2
            return max(2, target_w), max(2, target_h)
    return src_w - (src_w % 2), src_h - (src_h % 2)


def build_video_filter(src_w, src_h, resolution="1080p", aspect_mode="stretch_16_9"):
    """Build FFmpeg video scale filter supporting 4:3 Stretched (0px black bars) or Original AR."""
    target_w, target_h = compute_target_dimensions(src_w, src_h, resolution, aspect_mode)
    if aspect_mode == "original":
        vf = (
            f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease:flags=bilinear,"
            f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2:black,"
            f"setsar=1,format=yuv420p"
        )
    else:
        # stretch_16_9: stretches 4:3 (e.g. CS2 1280x960, 1440x1080) to full 16:9 with 0px black bars
        vf = f"scale={target_w}:{target_h}:flags=bilinear,setsar=1,format=yuv420p"
    return vf, target_w, target_h


def probe_ddagrab_works(timeout_sec=2.0):
    """Test whether FFmpeg ddagrab can actually open Desktop Duplication on this desktop."""
    if not FFMPEG_BIN:
        return False, "FFmpeg missing"

    cmd = [
        FFMPEG_BIN, "-hide_banner", "-v", "error",
        "-filter_complex", "ddagrab=framerate=30:dup_frames=1,hwdownload,format=bgra",
        "-t", "0.2",
        "-f", "null", "-",
    ]
    proc = silent_run(cmd, timeout=timeout_sec)
    if proc and proc.returncode == 0:
        return True, "ddagrab active"
    err = (proc.stderr or "").strip() if proc else "ddagrab timeout"
    first_line = err.splitlines()[0] if err else "ddagrab failed"
    return False, first_line


def detect_capture_backend(run_ddagrab_probe=True):
    """Return best working screen capture backend: ddagrab > wgc > mss > none."""
    if run_ddagrab_probe and FFMPEG_BIN:
        ok, _ = probe_ddagrab_works(timeout_sec=2.0)
        if ok:
            return "ddagrab"
    if WindowsCapture is not None:
        return "wgc"
    if mss is not None:
        return "mss"
    return "none"


# -----------------------------------------------------------------------------
# 7. NO-FOCUS-STEAL OSD & AUDIO CUE
# -----------------------------------------------------------------------------
def play_audio_cue():
    """Play synthetic cyber audio cue on clip captured without blocking or leaking into audio buffer."""
    if not config_mgr.get("audio_cue_enabled", True):
        return
    if os.environ.get("REVS_DISABLE_OSD") == "1":
        return

    try:
        if "replay_engine" in globals() and replay_engine is not None:
            replay_engine.audio_engine.notify_audio_cue(0.35)
    except Exception:
        pass

    def _beep_worker():
        try:
            import winsound
            winsound.Beep(880, 70)
            winsound.Beep(1760, 110)
        except Exception:
            pass

    threading.Thread(target=_beep_worker, daemon=True).start()


class NoFocusOSD:
    """Windows API overlay notification that NEVER steals focus or drops Alt+Tab."""

    @classmethod
    def show(cls, title, subtitle):
        if sys.platform != "win32" or os.environ.get("REVS_DISABLE_OSD") == "1":
            return
        threading.Thread(target=cls._show_worker, args=(title, subtitle), daemon=True).start()

    @classmethod
    def _show_worker(cls, title, subtitle):
        try:
            user32 = ctypes.windll.user32
            gdi32 = ctypes.windll.gdi32
            kernel32 = ctypes.windll.kernel32

            WS_POPUP = 0x80000000
            WS_EX_TOPMOST = 0x00000008
            WS_EX_TOOLWINDOW = 0x00000080
            WS_EX_NOACTIVATE = 0x08000000
            SW_SHOWNOACTIVATE = 4

            screen_w = user32.GetSystemMetrics(0)
            win_w = 350
            win_h = 75
            x = screen_w - win_w - 25
            y = 30

            LRESULT = ctypes.c_ssize_t
            user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            user32.DefWindowProcW.restype = LRESULT
            gdi32.TextOutW.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.LPCWSTR, ctypes.c_int]
            gdi32.TextOutW.restype = wintypes.BOOL

            WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

            def wnd_proc(hwnd, msg, wparam, lparam):
                if msg == 0x000F:  # WM_PAINT
                    ps = ctypes.create_string_buffer(72)
                    hdc = user32.BeginPaint(hwnd, ps)

                    bg_brush = gdi32.CreateSolidBrush(0x181112)
                    rect = wintypes.RECT(0, 0, win_w, win_h)
                    user32.FillRect(hdc, ctypes.byref(rect), bg_brush)
                    gdi32.DeleteObject(bg_brush)

                    border_pen = gdi32.CreatePen(0, 2, 0xF755A8)
                    old_pen = gdi32.SelectObject(hdc, border_pen)
                    null_brush = gdi32.GetStockObject(5)
                    old_brush = gdi32.SelectObject(hdc, null_brush)
                    gdi32.Rectangle(hdc, 0, 0, win_w, win_h)
                    gdi32.SelectObject(hdc, old_pen)
                    gdi32.SelectObject(hdc, old_brush)
                    gdi32.DeleteObject(border_pen)

                    gdi32.SetBkMode(hdc, 1)
                    gdi32.SetTextColor(hdc, 0xFFFFFF)
                    gdi32.TextOutW(hdc, 18, 14, title, len(title))

                    gdi32.SetTextColor(hdc, 0xC49BE8)
                    gdi32.TextOutW(hdc, 18, 42, subtitle, len(subtitle))

                    user32.EndPaint(hwnd, ps)
                    return 0
                elif msg == 0x0002:
                    return 0
                return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

            wnd_proc_cb = WNDPROC(wnd_proc)
            class_name = f"RevsClipperOSD_{time.time_ns()}"
            kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
            kernel32.GetModuleHandleW.restype = wintypes.HMODULE
            h_inst = kernel32.GetModuleHandleW(None)

            class WNDCLASSEX(ctypes.Structure):
                _fields_ = [
                    ("cbSize", wintypes.UINT),
                    ("style", wintypes.UINT),
                    ("lpfnWndProc", WNDPROC),
                    ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int),
                    ("hInstance", wintypes.HINSTANCE),
                    ("hIcon", wintypes.HICON),
                    ("hCursor", wintypes.HCURSOR),
                    ("hbrBackground", wintypes.HBRUSH),
                    ("lpszMenuName", wintypes.LPCWSTR),
                    ("lpszClassName", wintypes.LPCWSTR),
                    ("hIconSm", wintypes.HICON),
                ]

            wndclass = WNDCLASSEX()
            wndclass.cbSize = ctypes.sizeof(WNDCLASSEX)
            wndclass.lpfnWndProc = wnd_proc_cb
            wndclass.hInstance = h_inst
            wndclass.lpszClassName = class_name
            user32.RegisterClassExW(ctypes.byref(wndclass))

            hwnd = user32.CreateWindowExW(
                WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
                class_name,
                "Revs Clipper OSD",
                WS_POPUP,
                x, y, win_w, win_h,
                None, None, h_inst, None,
            )

            if hwnd:
                user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
                user32.UpdateWindow(hwnd)

                start = time.monotonic()
                msg = wintypes.MSG()
                while time.monotonic() - start < 2.5 and not _APP_SHUTTING_DOWN.is_set():
                    if user32.PeekMessageW(ctypes.byref(msg), hwnd, 0, 0, 1):
                        user32.TranslateMessage(ctypes.byref(msg))
                        user32.DispatchMessageW(ctypes.byref(msg))
                    time.sleep(0.02)

                user32.DestroyWindow(hwnd)
        except Exception:
            pass


# -----------------------------------------------------------------------------
# 8. CLIPBOARD MANAGER (CF_HDROP DISCORD PASTE)
# -----------------------------------------------------------------------------
class DROPFILES(ctypes.Structure):
    _fields_ = [
        ("pFiles", wintypes.DWORD),
        ("pt", wintypes.POINT),
        ("fNC", wintypes.BOOL),
        ("fWide", wintypes.BOOL),
    ]


def copy_file_to_clipboard(file_path):
    """Copy an actual video/image file to Windows Clipboard (CF_HDROP) for direct Ctrl+V paste."""
    abs_path = os.path.abspath(file_path)
    if not os.path.exists(abs_path):
        return False

    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
        kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
        kernel32.GlobalLock.restype = ctypes.c_void_p
        kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
        kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]

        user32.OpenClipboard.argtypes = [wintypes.HWND]
        user32.OpenClipboard.restype = wintypes.BOOL
        user32.EmptyClipboard.restype = wintypes.BOOL
        user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
        user32.SetClipboardData.restype = wintypes.HANDLE
        user32.CloseClipboard.restype = wintypes.BOOL

        CF_HDROP = 15
        GHND = 0x0042

        wide_path = abs_path + "\0\0"
        encoded = wide_path.encode("utf-16le")
        df = DROPFILES(ctypes.sizeof(DROPFILES), wintypes.POINT(0, 0), False, True)
        total_size = ctypes.sizeof(DROPFILES) + len(encoded)

        hGlobal = kernel32.GlobalAlloc(GHND, total_size)
        if hGlobal:
            pGlobal = kernel32.GlobalLock(hGlobal)
            if pGlobal:
                ctypes.memmove(pGlobal, ctypes.byref(df), ctypes.sizeof(DROPFILES))
                ctypes.memmove(pGlobal + ctypes.sizeof(DROPFILES), encoded, len(encoded))
                kernel32.GlobalUnlock(hGlobal)

                if user32.OpenClipboard(None):
                    user32.EmptyClipboard()
                    user32.SetClipboardData(CF_HDROP, hGlobal)
                    user32.CloseClipboard()
                    return True
    except Exception:
        pass

    try:
        ps_cmd = f"Set-Clipboard -Path '{abs_path}'"
        silent_run(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd], timeout=5)
        return True
    except Exception:
        return False


# -----------------------------------------------------------------------------
# 9. ACTIVE GAME DETECTOR (GAMEPROCESSWATCHER + STICKY PID & FULLSCREEN DETECT)
# -----------------------------------------------------------------------------
KNOWN_GAMES_MAP = {
    "valorant-win64-shipping.exe": "Valorant",
    "valorant.exe": "Valorant",
    "cs2.exe": "Counter-Strike 2",
    "csgo.exe": "Counter-Strike 2",
    "bannerlord.exe": "Mount & Blade II: Bannerlord",
    "projectzomboid64.exe": "Project Zomboid",
    "projectzomboid32.exe": "Project Zomboid",
    "gw2-64.exe": "Guild Wars 2",
    "leagueclientux.exe": "League of Legends",
    "league of legends.exe": "League of Legends",
    "fortniteclient-win64-shipping.exe": "Fortnite",
    "gta5.exe": "GTA V",
    "r5apex.exe": "Apex Legends",
    "overwatch.exe": "Overwatch 2",
    "javaw.exe": "Minecraft",
    "minecraft.exe": "Minecraft",
    "rocketleague.exe": "Rocket League",
    "cyberpunk2077.exe": "Cyberpunk 2077",
    "rainbowsix.exe": "Rainbow Six Siege",
    "dota2.exe": "Dota 2",
    "eldenring.exe": "Elden Ring",
    "pubg.exe": "PUBG",
    "tslgame.exe": "PUBG",
    "rustclient.exe": "Rust",
    "escapefromtarkov.exe": "Escape from Tarkov",
    "helldivers2.exe": "Helldivers 2",
    "deadlock.exe": "Deadlock",
    "bg3.exe": "Baldur's Gate 3",
    "bg3_dx11.exe": "Baldur's Gate 3",
    "witcher3.exe": "The Witcher 3",
    "rdr2.exe": "Red Dead Redemption 2",
    "cod.exe": "Call of Duty",
    "bf2042.exe": "Battlefield 2042",
    "destiny2.exe": "Destiny 2",
    "warframe.x64.exe": "Warframe",
    "pathofexile.exe": "Path of Exile",
    "pathofexilesteam.exe": "Path of Exile",
    "palworld-win64-shipping.exe": "Palworld",
    "marvel-win64-shipping.exe": "Marvel Rivals",
}

NON_GAME_EXES = {
    "explorer.exe", "dwm.exe", "shellexperiencehost.exe", "searchhost.exe",
    "startmenuexperiencehost.exe", "applicationframehost.exe", "lockapp.exe",
    "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe",
    "discord.exe", "discordptb.exe", "discordcanary.exe",
    "code.exe", "devenv.exe", "windowsterminal.exe", "powershell.exe", "cmd.exe", "conhost.exe",
    "steam.exe", "steamwebhelper.exe", "epicgameslauncher.exe", "riotclientux.exe",
    "obs64.exe", "vlc.exe", "spotify.exe", "telegram.exe", "whatsapp.exe",
    "revs_clipper_studio.exe", "revs_media_studio.exe", "revs_novel_studio.exe", "revs_hub.exe",
    "python.exe", "pythonw.exe", "py.exe",
}


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def _is_window_fullscreen(hwnd):
    """Return True if hwnd covers its monitor bounds (borderless or exclusive fullscreen)."""
    if not hwnd or sys.platform != "win32":
        return False
    try:
        user32 = ctypes.windll.user32
        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return False
        hmon = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
        if not hmon:
            return False
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if not user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            return False
        m = mi.rcMonitor
        win_w = rect.right - rect.left
        win_h = rect.bottom - rect.top
        mon_w = m.right - m.left
        mon_h = m.bottom - m.top
        return (
            mon_w > 0
            and mon_h > 0
            and win_w >= mon_w - 4
            and win_h >= mon_h - 4
            and rect.left <= m.left + 4
            and rect.top <= m.top + 4
        )
    except Exception:
        return False


class GameProcessWatcher:
    """Detects active game name & sticky PID (preserved across Alt+Tab until the game exits)."""

    def __init__(self, auto_start=True):
        self.current_game = "Genel_Oyun"
        self.current_exe = ""
        self.current_game_pid = None
        self.is_game_focused = False
        self._running = False
        self._thread = None
        if auto_start:
            self.start()

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()

    def _is_pid_alive(self, pid):
        if not pid:
            return False
        if wloop is not None:
            return wloop.is_pid_alive(pid)
        return False

    def _watch_loop(self):
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        my_pid = os.getpid()

        while self._running and not _APP_SHUTTING_DOWN.is_set():
            try:
                # Clear sticky game PID if the tracked game process has exited
                if self.current_game_pid and not self._is_pid_alive(self.current_game_pid):
                    self.current_game_pid = None
                    self.current_exe = ""
                    self.current_game = "Genel_Oyun"
                    self.is_game_focused = False

                hwnd = user32.GetForegroundWindow()
                if hwnd:
                    pid = wintypes.DWORD()
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    fg_pid = int(pid.value)
                    if fg_pid > 0 and fg_pid != my_pid:
                        hProc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, fg_pid)
                        if hProc:
                            path_buf = ctypes.create_unicode_buffer(1024)
                            size = wintypes.DWORD(1024)
                            kernel32.QueryFullProcessImageNameW(hProc, 0, path_buf, ctypes.byref(size))
                            kernel32.CloseHandle(hProc)
                            exe_name = os.path.basename(path_buf.value).lower()

                            if exe_name in KNOWN_GAMES_MAP:
                                self.current_game = KNOWN_GAMES_MAP[exe_name]
                                self.current_exe = exe_name
                                self.current_game_pid = fg_pid
                                self.is_game_focused = True
                            elif exe_name and exe_name not in NON_GAME_EXES and (
                                any(k in exe_name for k in ("-win64-shipping", "game", "play"))
                                or _is_window_fullscreen(hwnd)
                            ):
                                raw_name = Path(exe_name).stem.replace("-win64-shipping", "").replace("-", " ").replace("_", " ").title().strip()
                                self.current_game = raw_name or "Genel_Oyun"
                                self.current_exe = exe_name
                                self.current_game_pid = fg_pid
                                self.is_game_focused = True
                            else:
                                # User Alt+Tabbed to desktop/browser/Clipper: keep sticky current_game_pid alive!
                                self.is_game_focused = False
                    else:
                        self.is_game_focused = False
            except Exception:
                pass
            time.sleep(1.0)


game_watcher = GameProcessWatcher(auto_start=not _IS_HEALTH_CHECK)


# -----------------------------------------------------------------------------
# 10. LIBRARY MANAGER & MULTI-TRACK STARTER DEMO CLIP
# -----------------------------------------------------------------------------
def _invalidate_audio_cache_for_clip(clip_id):
    """Remove any cached extracted .m4a tracks for a clip."""
    safe_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(clip_id or ""))
    if not safe_id or not os.path.isdir(AUDIO_CACHE_DIR):
        return
    for track in TRACK_INDEX_MAP:
        p = os.path.join(AUDIO_CACHE_DIR, f"{safe_id}_{track}.m4a")
        if os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass


class LibraryManager:
    def __init__(self, auto_starter=True):
        self.index_file = INDEX_FILE
        self.clips = []
        self.load_index()
        if auto_starter and not _IS_HEALTH_CHECK and os.environ.get("REVS_SKIP_STARTER_CLIP") != "1":
            self.ensure_starter_sample_clip()

    def load_index(self):
        if os.path.exists(self.index_file):
            try:
                with open(self.index_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.clips = data if isinstance(data, list) else []
            except Exception as e:
                print(f"[Library] Error loading clips index: {e}")
                self.clips = []
        else:
            self.clips = []
            if not _IS_HEALTH_CHECK:
                self.save_index()

    def save_index(self):
        try:
            os.makedirs(os.path.dirname(self.index_file), exist_ok=True)
            with open(self.index_file, "w", encoding="utf-8") as f:
                json.dump(self.clips, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Library] Error saving index: {e}")

    def add_clip(self, clip_meta):
        self.clips.insert(0, clip_meta)
        self.save_index()
        self.enforce_storage_quota()

    def get_clip(self, clip_id):
        for c in self.clips:
            if c.get("id") == clip_id:
                return c
        self.load_index()
        for c in self.clips:
            if c.get("id") == clip_id:
                return c
        return None

    def delete_clip(self, clip_id):
        clip = self.get_clip(clip_id)
        if not clip:
            return False
        full_path = clip.get("full_path")
        thumb_path = clip.get("thumb_full_path")
        if full_path and os.path.exists(full_path):
            try:
                os.remove(full_path)
            except Exception:
                pass
        if thumb_path and os.path.exists(thumb_path):
            try:
                os.remove(thumb_path)
            except Exception:
                pass
        _invalidate_audio_cache_for_clip(clip_id)
        self.clips = [c for c in self.clips if c.get("id") != clip_id]
        self.save_index()
        return True

    def rename_clip(self, clip_id, new_title):
        clip = self.get_clip(clip_id)
        if not clip:
            return {"success": False, "error": "Clip not found"}
        cleaned_title = str(new_title or "").strip()
        if not cleaned_title:
            return {"success": False, "error": "Title cannot be empty"}
        clip["title"] = cleaned_title
        self.save_index()
        return {"success": True, "clip": clip}

    def toggle_favorite(self, clip_id):
        clip = self.get_clip(clip_id)
        if clip:
            clip["favorite"] = not clip.get("favorite", False)
            self.save_index()
            return clip["favorite"]
        return False

    def enforce_storage_quota(self):
        quota_gb = config_mgr.get("storage_quota_gb", 50)
        if not quota_gb or quota_gb <= 0:
            return

        total_bytes = 0
        for root, _, files in os.walk(LIBRARY_DIR):
            for file in files:
                try:
                    total_bytes += os.path.getsize(os.path.join(root, file))
                except Exception:
                    pass

        max_bytes = quota_gb * 1024 * 1024 * 1024
        if total_bytes > max_bytes:
            candidates = sorted(
                [c for c in self.clips if not c.get("favorite", False)],
                key=lambda x: x.get("created_at", 0),
            )
            for c in candidates:
                if total_bytes <= max_bytes:
                    break
                clip_bytes = (c.get("size_mb", 0) or 0) * 1024 * 1024
                self.delete_clip(c.get("id"))
                total_bytes -= clip_bytes

    def ensure_starter_sample_clip(self):
        """Generate a 6-second 1080p 60FPS 4-track starter demo clip if library is empty."""
        if len(self.clips) > 0 or not FFMPEG_BIN:
            return

        demo_clip_name = "Revs_Clipper_Demo_MultiTrack.mp4"
        demo_game_dir = os.path.join(CLIPS_DIR, "Revs_Demo")
        os.makedirs(demo_game_dir, exist_ok=True)
        demo_clip_path = os.path.join(demo_game_dir, demo_clip_name)
        demo_thumb_path = os.path.join(THUMBNAILS_DIR, "Revs_Clipper_Demo_MultiTrack.jpg")

        if not os.path.exists(demo_clip_path):
            enc_params, _ = get_ffmpeg_encoder_params("auto", target_fps=60, bitrate_mbps=8)
            cmd = [
                FFMPEG_BIN, "-y",
                "-f", "lavfi", "-i", "testsrc2=duration=6:size=1920x1080:rate=60",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=6",
                "-f", "lavfi", "-i", "sine=frequency=660:sample_rate=48000:duration=6",
                "-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000:duration=6",
                "-filter_complex",
                "[1:a]aformat=channel_layouts=stereo,volume=0.12[ag];"
                "[2:a]aformat=channel_layouts=stereo,volume=0.10[ad];"
                "[3:a]aformat=channel_layouts=stereo,volume=0.08[am];"
                "[ag]asplit=2[ag1][ag2];"
                "[ad]asplit=2[ad1][ad2];"
                "[am]asplit=2[am1][am2];"
                "[ag1][ad1][am1]amix=inputs=3:duration=longest:normalize=0[amix]",
                "-map", "0:v:0",
                "-map", "[amix]",
                "-map", "[ag2]",
                "-map", "[ad2]",
                "-map", "[am2]",
                *enc_params,
                "-c:a", "aac", "-b:a", "192k",
                "-metadata:s:a:0", "title=Full Mix", "-metadata:s:a:0", "handler_name=Full Mix", "-disposition:a:0", "default",
                "-metadata:s:a:1", "title=Game", "-metadata:s:a:1", "handler_name=Game", "-disposition:a:1", "0",
                "-metadata:s:a:2", "title=Discord", "-metadata:s:a:2", "handler_name=Discord", "-disposition:a:2", "0",
                "-metadata:s:a:3", "title=Mic", "-metadata:s:a:3", "handler_name=Mic", "-disposition:a:3", "0",
                "-movflags", "+faststart+use_metadata_tags",
                demo_clip_path,
            ]
            silent_run(cmd, timeout=20)

        if os.path.exists(demo_clip_path) and not os.path.exists(demo_thumb_path):
            silent_run(
                [FFMPEG_BIN, "-y", "-ss", "00:00:00.5", "-i", demo_clip_path, "-frames:v", "1", "-q:v", "3", demo_thumb_path],
                timeout=8,
            )

        if os.path.exists(demo_clip_path):
            size_mb = round(os.path.getsize(demo_clip_path) / (1024 * 1024), 2)
            meta = {
                "id": "starter_demo_multitrack",
                "title": "Hoş Geldiniz — Revs Clipper Studio v1.0 Çok Kanallı Demo",
                "game": "Revs Demo",
                "filename": demo_clip_name,
                "rel_path": f"Clips/Revs_Demo/{demo_clip_name}",
                "full_path": demo_clip_path,
                "thumb_rel_path": "Thumbnails/Revs_Clipper_Demo_MultiTrack.jpg",
                "thumb_full_path": demo_thumb_path,
                "duration": 6.0,
                "size_mb": size_mb,
                "resolution": "1920x1080",
                "fps": 60,
                "created_at": int(time.time()),
                "favorite": True,
                "tags": ["demo", "multitrack", "60fps"],
                "is_trimmed": False,
                "audio_tracks": ["mix", "game", "discord", "mic"],
                "has_separate_discord": True,
            }
            self.clips.append(meta)
            self.save_index()


library_mgr = LibraryManager(auto_starter=False)


def get_available_audio_inputs():
    """Detect audio input devices via FFmpeg DirectShow (and soundcard fallback)."""
    devices = []
    if FFMPEG_BIN:
        try:
            proc = silent_run(
                [FFMPEG_BIN, "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
                capture_output=True,
                text=False,
                timeout=5,
            )
            if proc and proc.stderr:
                err = proc.stderr.decode("utf-8", errors="ignore")
                for line in err.splitlines():
                    if "(audio)" in line:
                        m = re.search(r'"([^"]+)"\s+\(audio\)', line)
                        if m and m.group(1) not in devices:
                            devices.append(m.group(1))
        except Exception:
            pass
    if not devices and sc is not None:
        try:
            for mic in sc.all_microphones(include_loopback=False):
                if mic.name and mic.name not in devices:
                    devices.append(mic.name)
        except Exception:
            pass
    return devices


def get_primary_screen_size():
    """Return actual primary screen width and height in pixels."""
    try:
        user32 = ctypes.windll.user32
        user32.SetProcessDPIAware()
        w = user32.GetSystemMetrics(0)
        h = user32.GetSystemMetrics(1)
        if w > 0 and h > 0:
            return int(w), int(h)
    except Exception:
        pass
    if mss is not None:
        try:
            with mss.MSS() as sct:
                mon = sct.monitors[1]
                return int(mon["width"]), int(mon["height"])
        except Exception:
            pass
    return 1920, 1080


# -----------------------------------------------------------------------------
# 11. MULTI-TRACK AUDIO ENGINE (PROCESS-LOCKED GAME + DISCORD + MIC + LIMITER)
# -----------------------------------------------------------------------------
def soft_limit_pcm(samples_f32):
    """Apply transparent soft-knee tanh limiting above 0.85 full-scale to prevent digital crackling."""
    if np is None:
        return samples_f32
    x = samples_f32 / 32768.0
    knee = 0.85
    headroom = 0.14  # ceiling ~ 0.99
    abs_x = np.abs(x)
    over = abs_x > knee
    if np.any(over):
        limited = np.sign(x) * (knee + headroom * np.tanh((abs_x - knee) / headroom))
        x = np.where(over, limited, x)
    return np.clip(x * 32767.0, -32768.0, 32767.0).astype(np.int16)


class MultiTrackAudioEngine:
    """Independent, non-blocking 3-channel audio ring buffer (48kHz Stereo s16le, max 120s):
      1. game    : Default 'active_game' -> INCLUDE_TARGET_PROCESS_TREE(active_game_pid)
                   so Clipper sounds, UI player, Discord & Windows notifications NEVER leak!
                   Fallback ('all_except_discord' or no active game) -> EXCLUDE_TARGET_PROCESS_TREE
                   (discord_pid or os.getpid()) + active UI playback & audio-cue gating.
      2. discord : INCLUDE_TARGET_PROCESS_TREE(discord_pid) (auto-reattaches on PID changes)
      3. mic     : Independent microphone capture thread (skips cleanly if disabled)
    """

    def __init__(self):
        self.is_running = False
        self._stop_event = threading.Event()
        self._ui_playback_active = threading.Event()
        self._cue_playing_until = 0.0

        self._game_lock = threading.Lock()
        self._discord_lock = threading.Lock()
        self._mic_lock = threading.Lock()

        # Each entry: (mono_start_sec, pcm_bytes_48khz_stereo_s16le)
        self._game_buf = collections.deque()
        self._discord_buf = collections.deque()
        self._mic_buf = collections.deque()

        self.process_loopback_ok = False
        self.audio_mode = "standard"  # "multitrack" or "standard"
        self.game_capture_mode = "all_except_discord"  # "active_game" or "all_except_discord"
        self.audio_mode_label = tr_py("audio_mode_standard")
        self.active_game_pid = None
        self.discord_pid = None
        self.discord_detected = False
        self.last_error = None

        self._game_capturer = None
        self._discord_capturer = None
        self._watcher_thread = None
        self._fallback_game_thread = None
        self._mic_thread = None
        self._attach_lock = threading.Lock()

    def get_audio_mode_label(self, lang=None):
        """Return localized audio mode label dynamically based on active language."""
        if not self.process_loopback_ok or self.audio_mode != "multitrack":
            return tr_py("audio_mode_standard", lang=lang)
        if self.game_capture_mode == "active_game" and self.active_game_pid:
            gname = game_watcher.current_game or tr_py("default_game_name", lang=lang)
            return tr_py("audio_mode_game_locked", lang=lang, game=gname)
        if self._game_capturer is not None:
            return tr_py("audio_mode_system_no_discord", lang=lang)
        return tr_py("audio_mode_multitrack", lang=lang)

    def set_ui_playback_active(self, active):
        if active:
            self._ui_playback_active.set()
        else:
            self._ui_playback_active.clear()

    def notify_audio_cue(self, duration_sec=0.35):
        self._cue_playing_until = max(self._cue_playing_until, time.monotonic() + float(duration_sec))

    def _should_gate_fallback_game(self):
        if self.game_capture_mode == "active_game":
            return False
        return self._ui_playback_active.is_set() or (time.monotonic() < self._cue_playing_until)

    def _on_game_chunk(self, mono_start, pcm_bytes):
        if not pcm_bytes:
            return
        if self._should_gate_fallback_game():
            pcm_bytes = b"\x00" * len(pcm_bytes)
        self._append_chunk(self._game_buf, self._game_lock, mono_start, pcm_bytes)

    def _max_seconds(self):
        return min(max(int(config_mgr.get("max_buffer_seconds", 120)), 15), 120)

    def _append_chunk(self, buf, lock, mono_start, pcm_bytes):
        if not pcm_bytes:
            return
        max_sec = float(self._max_seconds()) + 4.0
        cutoff = time.monotonic() - max_sec
        with lock:
            buf.append((mono_start, pcm_bytes))
            while buf and buf[0][0] < cutoff:
                buf.popleft()

    def start(self):
        if self.is_running:
            return True
        self.is_running = True
        self._stop_event.clear()
        self.last_error = None

        with self._game_lock:
            self._game_buf.clear()
        with self._discord_lock:
            self._discord_buf.clear()
        with self._mic_lock:
            self._mic_buf.clear()

        pl_ok = False
        pl_detail = "wasapi_loopback unavailable"
        if wloop is not None:
            try:
                pl_ok, pl_detail = wloop.probe_process_loopback_support()
            except Exception as e:
                pl_ok, pl_detail = False, str(e)

        self.process_loopback_ok = pl_ok
        if pl_ok:
            self.audio_mode = "multitrack"
            self.audio_mode_label = tr_py("audio_mode_multitrack")
            self._reconcile_process_loopback()
            self._watcher_thread = threading.Thread(
                target=self._discord_watcher_loop, name="ProcessAudioWatcher", daemon=True
            )
            self._watcher_thread.start()
        else:
            self.audio_mode = "standard"
            self.game_capture_mode = "all_except_discord"
            self.audio_mode_label = tr_py("audio_mode_standard")
            self.last_error = tr_py("err_loopback_fallback", detail=pl_detail)
            self._fallback_game_thread = threading.Thread(
                target=self._fallback_system_loop, name="FallbackSystemAudio", daemon=True
            )
            self._fallback_game_thread.start()

        self._mic_thread = threading.Thread(
            target=self._mic_capture_loop, name="MicAudioThread", daemon=True
        )
        self._mic_thread.start()
        return True

    def stop(self):
        self.is_running = False
        self._stop_event.set()
        with self._attach_lock:
            if self._game_capturer:
                try:
                    self._game_capturer.stop()
                except Exception:
                    pass
                self._game_capturer = None
            if self._discord_capturer:
                try:
                    self._discord_capturer.stop()
                except Exception:
                    pass
                self._discord_capturer = None

    def reconcile_now(self):
        """Immediately re-evaluate active game PID / game_audio_source / Discord PID bindings."""
        if self.is_running and self.process_loopback_ok:
            threading.Thread(target=self._reconcile_process_loopback, daemon=True).start()

    def _reconcile_process_loopback(self):
        """Bind Game channel to INCLUDE(active_game_pid) when active_game mode & game PID alive;
        otherwise EXCLUDE(discord_pid or os.getpid()), and bind Discord channel to INCLUDE(discord_pid).
        """
        if not self.is_running or self._stop_event.is_set() or wloop is None:
            return
        with self._attach_lock:
            new_dpid = wloop.find_discord_root_pid()
            src_pref = config_mgr.get("game_audio_source", "active_game")
            cand_gpid = game_watcher.current_game_pid
            game_alive = bool(cand_gpid and wloop.is_pid_alive(cand_gpid))

            if src_pref == "active_game" and game_alive:
                desired_game_target = int(cand_gpid)
                desired_game_include = True
                desired_mode = "active_game"
            else:
                desired_game_target = int(new_dpid) if new_dpid else os.getpid()
                desired_game_include = False
                desired_mode = "all_except_discord"

            need_game_restart = (
                self._game_capturer is None
                or not self._game_capturer.active
                or self._game_capturer.target_pid != desired_game_target
                or self._game_capturer.include_tree != desired_game_include
            )
            need_discord_restart = (
                (new_dpid is not None and (
                    self._discord_capturer is None
                    or not self._discord_capturer.active
                    or self._discord_capturer.target_pid != new_dpid
                ))
                or (new_dpid is None and self._discord_capturer is not None)
            )

            if need_game_restart:
                if self._game_capturer:
                    self._game_capturer.stop()
                    self._game_capturer = None
                g_cap = wloop.ProcessLoopbackCapturer(
                    name="game",
                    target_pid=desired_game_target,
                    include_tree=desired_game_include,
                    on_chunk=self._on_game_chunk,
                    on_error=lambda err: setattr(self, "last_error", f"Game audio: {err}"),
                )
                if g_cap.start(wait_ready_sec=1.5):
                    self._game_capturer = g_cap
                    self.game_capture_mode = desired_mode
                    self.active_game_pid = desired_game_target if desired_mode == "active_game" else None
                else:
                    self.process_loopback_ok = False
                    self.audio_mode = "standard"
                    self.game_capture_mode = "all_except_discord"
                    self.audio_mode_label = tr_py("audio_mode_standard")
                    self.last_error = tr_py("err_loopback_start", detail=g_cap.last_error)
                    if not (self._fallback_game_thread and self._fallback_game_thread.is_alive()):
                        self._fallback_game_thread = threading.Thread(
                            target=self._fallback_system_loop, daemon=True
                        )
                        self._fallback_game_thread.start()
                    return

            if need_discord_restart:
                if self._discord_capturer:
                    self._discord_capturer.stop()
                    self._discord_capturer = None
                if new_dpid is not None:
                    d_cap = wloop.ProcessLoopbackCapturer(
                        name="discord",
                        target_pid=new_dpid,
                        include_tree=True,
                        on_chunk=lambda ts, pcm: self._append_chunk(self._discord_buf, self._discord_lock, ts, pcm),
                        on_error=lambda err: setattr(self, "last_error", f"Discord audio: {err}"),
                    )
                    if d_cap.start(wait_ready_sec=1.5):
                        self._discord_capturer = d_cap

            self.discord_pid = new_dpid
            self.discord_detected = new_dpid is not None
            if self.game_capture_mode == "active_game":
                gname = game_watcher.current_game or tr_py("default_game_name")
                self.audio_mode_label = tr_py("audio_mode_game_locked", game=gname)
            else:
                self.audio_mode_label = tr_py("audio_mode_system_no_discord")

    def _discord_watcher_loop(self):
        """Watch active game PID & Discord PID changes every 1.2s for seamless audio isolation."""
        while self.is_running and not self._stop_event.is_set() and not _APP_SHUTTING_DOWN.is_set():
            for _ in range(12):  # 1.2s in 100ms ticks
                if self._stop_event.is_set() or _APP_SHUTTING_DOWN.is_set():
                    return
                time.sleep(0.1)
            if not self.process_loopback_ok:
                return
            try:
                self._reconcile_process_loopback()
            except Exception:
                pass

    def _fallback_system_loop(self):
        """Fallback standard WASAPI loopback (captures all system audio into game_buf with UI gating)."""
        ensure_interactive_desktop()
        if sc is None:
            return
        try:
            spk = sc.default_speaker()
            if not spk:
                return
            loopback = sc.get_microphone(id=str(spk.name), include_loopback=True)
            if not loopback:
                return
            with loopback.recorder(samplerate=AUDIO_SAMPLE_RATE, channels=2) as rec:
                while self.is_running and not self._stop_event.is_set() and not _APP_SHUTTING_DOWN.is_set():
                    data = rec.record(numframes=4800)
                    mono_end = time.monotonic()
                    if np is not None:
                        pcm = (np.clip(data, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes()
                    else:
                        pcm = data.tobytes()
                    self._on_game_chunk(mono_end - 0.1, pcm)
        except Exception as e:
            self.last_error = f"Fallback system audio error: {e}"

    def _mic_capture_loop(self):
        """Independent microphone capture thread (48kHz Stereo s16le)."""
        ensure_interactive_desktop()
        if sc is None:
            return

        while self.is_running and not self._stop_event.is_set() and not _APP_SHUTTING_DOWN.is_set():
            if not config_mgr.get("mic_enabled", True):
                time.sleep(0.25)
                continue

            active_dev_cfg = config_mgr.get("audio_input_device", "auto")
            try:
                mic_dev = None
                if active_dev_cfg and active_dev_cfg != "auto":
                    try:
                        mic_dev = sc.get_microphone(id=str(active_dev_cfg), include_loopback=False)
                    except Exception:
                        mic_dev = None
                if mic_dev is None:
                    mic_dev = sc.default_microphone()
                if not mic_dev:
                    time.sleep(1.5)
                    continue

                with mic_dev.recorder(samplerate=AUDIO_SAMPLE_RATE, channels=1) as rec:
                    while (
                        self.is_running
                        and not self._stop_event.is_set()
                        and not _APP_SHUTTING_DOWN.is_set()
                        and config_mgr.get("mic_enabled", True)
                        and config_mgr.get("audio_input_device", "auto") == active_dev_cfg
                    ):
                        data = rec.record(numframes=2400)  # 50ms chunks
                        mono_end = time.monotonic()
                        if np is not None:
                            arr = np.clip(data, -1.0, 1.0)
                            if arr.ndim == 2 and arr.shape[1] == 1:
                                stereo = np.repeat(arr, 2, axis=1)
                            elif arr.ndim == 1:
                                stereo = np.column_stack((arr, arr))
                            else:
                                stereo = arr[:, :2]
                            pcm = (stereo * 32767.0).astype(np.int16).tobytes()
                            self._append_chunk(self._mic_buf, self._mic_lock, mono_end - 0.05, pcm)
            except Exception:
                # Never crash or block game/discord audio if mic is busy/disconnected
                time.sleep(1.5)

    def get_buffer_bytes(self):
        total = 0
        with self._game_lock:
            total += sum(len(b) for _, b in self._game_buf)
        with self._discord_lock:
            total += sum(len(b) for _, b in self._discord_buf)
        with self._mic_lock:
            total += sum(len(b) for _, b in self._mic_buf)
        return total

    def _assemble_channel(self, buf, lock, start_mono, end_mono):
        """Render exact-duration 48kHz Stereo int16 array aligned to [start_mono, end_mono]."""
        duration = max(0.1, float(end_mono) - float(start_mono))
        n_samples = int(round(duration * AUDIO_SAMPLE_RATE))

        with lock:
            chunks = list(buf)

        if np is None:
            raw = bytearray(n_samples * AUDIO_BYTES_PER_FRAME)
            for ts, pcm in chunks:
                n_fr = len(pcm) // AUDIO_BYTES_PER_FRAME
                if n_fr <= 0:
                    continue
                if ts + (n_fr / AUDIO_SAMPLE_RATE) < start_mono or ts > end_mono:
                    continue
                dst_idx = int(round((ts - start_mono) * AUDIO_SAMPLE_RATE))
                src_off = 0
                if dst_idx < 0:
                    src_off = -dst_idx
                    dst_idx = 0
                copy_fr = min(n_fr - src_off, n_samples - dst_idx)
                if copy_fr > 0:
                    raw[dst_idx * 4:(dst_idx + copy_fr) * 4] = pcm[src_off * 4:(src_off + copy_fr) * 4]
            return bytes(raw)

        out = np.zeros((n_samples, 2), dtype=np.int16)
        expected_cursor = None

        for ts, pcm in chunks:
            n_fr = len(pcm) // AUDIO_BYTES_PER_FRAME
            if n_fr <= 0:
                continue
            chunk_end = ts + (n_fr / float(AUDIO_SAMPLE_RATE))
            if chunk_end <= start_mono or ts >= end_mono:
                continue

            raw_idx = int(round((ts - start_mono) * AUDIO_SAMPLE_RATE))
            # Smooth sub-30ms monotonic jitter for contiguous packets so there are zero clicks
            if expected_cursor is not None and abs(raw_idx - expected_cursor) <= int(0.03 * AUDIO_SAMPLE_RATE):
                dst_idx = expected_cursor
            else:
                dst_idx = raw_idx

            src_off = 0
            if dst_idx < 0:
                src_off = -dst_idx
                dst_idx = 0
            copy_fr = min(n_fr - src_off, n_samples - dst_idx)
            if copy_fr <= 0:
                continue

            samples = np.frombuffer(pcm, dtype=np.int16).reshape(-1, 2)
            out[dst_idx:dst_idx + copy_fr] = samples[src_off:src_off + copy_fr]
            expected_cursor = dst_idx + copy_fr

        return out

    def extract_aligned_tracks(self, start_mono, end_mono):
        """Return aligned 48kHz Stereo s16le bytes for mix, game, discord, and mic."""
        g_vol = float(config_mgr.get("game_audio_volume", 100)) / 100.0
        d_vol = float(config_mgr.get("discord_audio_volume", 100)) / 100.0
        m_vol = float(config_mgr.get("mic_audio_volume", 100)) / 100.0

        game_arr = self._assemble_channel(self._game_buf, self._game_lock, start_mono, end_mono)
        discord_arr = self._assemble_channel(self._discord_buf, self._discord_lock, start_mono, end_mono)
        mic_arr = self._assemble_channel(self._mic_buf, self._mic_lock, start_mono, end_mono)

        if np is not None:
            g_f = game_arr.astype(np.float32) * g_vol
            d_f = discord_arr.astype(np.float32) * d_vol
            m_f = mic_arr.astype(np.float32) * m_vol
            # Soft-knee tanh limiting prevents digital peak clipping when Game + Discord overlap
            mix_i16 = soft_limit_pcm(g_f + d_f + m_f)
            game_i16 = soft_limit_pcm(g_f)
            disc_i16 = soft_limit_pcm(d_f)
            mic_i16 = soft_limit_pcm(m_f)
            return {
                "mix": mix_i16.tobytes(),
                "game": game_i16.tobytes(),
                "discord": disc_i16.tobytes(),
                "mic": mic_i16.tobytes(),
                "has_separate_discord": self.audio_mode == "multitrack",
            }
        return {
            "mix": game_arr,
            "game": game_arr,
            "discord": discord_arr,
            "mic": mic_arr,
            "has_separate_discord": self.audio_mode == "multitrack",
        }


# -----------------------------------------------------------------------------
# 12. REPLAY BUFFER ENGINE (ZERO-DRIFT, 4:3 STRETCHED, 2s KEYFRAME SEGMENTS)
# -----------------------------------------------------------------------------
def mux_multitrack_mp4(raw_ts_bytes, tracks_dict, output_path):
    """Mux MPEG-TS video + 4 aligned 48kHz Stereo s16le PCM tracks into a 4-stream MP4."""
    if not FFMPEG_BIN:
        return False, "FFmpeg bulunamadı"

    temp_files = []
    try:
        track_order = ["mix", "game", "discord", "mic"]
        pcm_paths = []
        for name in track_order:
            pcm_bytes = tracks_dict.get(name, b"")
            if not pcm_bytes:
                pcm_bytes = b"\x00" * AUDIO_BYTES_PER_SEC
            fd, p = tempfile.mkstemp(prefix=f"revs_{name}_", suffix=".pcm")
            with os.fdopen(fd, "wb") as f:
                f.write(pcm_bytes)
            temp_files.append(p)
            pcm_paths.append(p)

        cmd = [
            FFMPEG_BIN, "-y", "-hide_banner", "-v", "error",
            "-fflags", "+genpts+discardcorrupt",
            "-f", "mpegts", "-i", "pipe:0",
            "-f", "s16le", "-ar", str(AUDIO_SAMPLE_RATE), "-ac", str(AUDIO_CHANNELS), "-i", pcm_paths[0],
            "-f", "s16le", "-ar", str(AUDIO_SAMPLE_RATE), "-ac", str(AUDIO_CHANNELS), "-i", pcm_paths[1],
            "-f", "s16le", "-ar", str(AUDIO_SAMPLE_RATE), "-ac", str(AUDIO_CHANNELS), "-i", pcm_paths[2],
            "-f", "s16le", "-ar", str(AUDIO_SAMPLE_RATE), "-ac", str(AUDIO_CHANNELS), "-i", pcm_paths[3],
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-map", "2:a:0",
            "-map", "3:a:0",
            "-map", "4:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-metadata:s:a:0", "title=Full Mix", "-metadata:s:a:0", "handler_name=Full Mix", "-disposition:a:0", "default",
            "-metadata:s:a:1", "title=Game", "-metadata:s:a:1", "handler_name=Game", "-disposition:a:1", "0",
            "-metadata:s:a:2", "title=Discord", "-metadata:s:a:2", "handler_name=Discord", "-disposition:a:2", "0",
            "-metadata:s:a:3", "title=Mic", "-metadata:s:a:3", "handler_name=Mic", "-disposition:a:3", "0",
            "-shortest",
            "-movflags", "+faststart+use_metadata_tags",
            output_path,
        ]

        proc = silent_popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        _, stderr_bytes = proc.communicate(input=raw_ts_bytes, timeout=20)
        _unregister_subprocess(proc)

        if proc.returncode != 0 or not os.path.exists(output_path) or os.path.getsize(output_path) < 1024:
            err_txt = (stderr_bytes or b"").decode("utf-8", errors="ignore").strip()
            return False, err_txt or f"FFmpeg mux failed (rc={proc.returncode})"
        return True, None
    except Exception as e:
        return False, str(e)
    finally:
        for p in temp_files:
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass


class ReplayBufferEngine:
    """In-Memory Circular Replay Buffer with:
      - Primary GPU capture via FFmpeg ddagrab, automatic fallback to paced WGC / MSS
      - 4:3 Stretched (0px black bars) & Original aspect ratio support
      - Automatic <0.3s recovery on game resolution change (16:9 <-> 4:3 Alt+Tab)
      - Clean 2-second IDR keyframe-aligned MPEG-TS segments in RAM (max 120s)
      - Independent 3-channel WASAPI Process Loopback audio engine
      - Real F6 live bookmark timestamps converted to clip-relative markers
      - ZERO fake/synthesized clips: transparent error reporting on failure
    """

    def __init__(self):
        self.is_running = False
        self.status = "stopped"  # stopped, starting, running, degraded, error
        self.last_error = None
        self.capture_backend = "none"
        self.current_source = "Beklemede"
        self.active_encoder = "auto"
        self.current_resolution = "1920x1080"

        self._stop_event = threading.Event()
        self._capture_thread = None
        self._capture_proc = None
        self._video_feeder_ctrl = None

        self._buffer_lock = threading.Lock()
        # Clean 2-second keyframe segments: deque of (start_mono, end_mono, ts_bytes)
        self._segments = collections.deque()
        # Currently accumulating live segment (always starts on PAT+PMT+IDR)
        self._current_seg_start = None
        self._current_seg_chunks = []

        self.audio_engine = MultiTrackAudioEngine()

    def _max_buffer_seconds(self):
        return min(max(int(config_mgr.get("max_buffer_seconds", 120)), 15), 120)

    def start(self):
        if self.is_running:
            return True

        if not FFMPEG_BIN:
            self.status = "degraded"
            self.last_error = "FFmpeg bulunamadı (C:\\Program Files\\Revs\\Shared\\bin\\ffmpeg.exe veya PATH)"
            self.is_running = False
            return False

        self.is_running = True
        self.status = "starting"
        self.last_error = None
        self._stop_event.clear()

        with self._buffer_lock:
            self._segments.clear()
            self._current_seg_start = None
            self._current_seg_chunks = []

        self.audio_engine.start()

        self._capture_thread = threading.Thread(target=self._capture_supervisor, name="CaptureSupervisor", daemon=True)
        self._capture_thread.start()
        return True

    def stop(self):
        self.is_running = False
        self.status = "stopped"
        self._stop_event.set()

        self.audio_engine.stop()
        self._stop_active_capture_handles()

        if self._capture_thread and self._capture_thread.is_alive():
            self._capture_thread.join(timeout=1.5)

        with self._buffer_lock:
            self._segments.clear()
            self._current_seg_start = None
            self._current_seg_chunks = []
        return True

    def _stop_active_capture_handles(self):
        if self._video_feeder_ctrl is not None:
            try:
                self._video_feeder_ctrl.stop()
            except Exception:
                pass
            self._video_feeder_ctrl = None

        if self._capture_proc is not None:
            proc = self._capture_proc
            self._capture_proc = None
            try:
                if proc.stdin:
                    proc.stdin.close()
            except Exception:
                pass
            try:
                proc.kill()
            except Exception:
                pass
            _unregister_subprocess(proc)

    def get_status(self):
        with self._buffer_lock:
            v_bytes = sum(len(seg_bytes) for _, _, seg_bytes in self._segments)
            v_bytes += sum(len(c) for c in self._current_seg_chunks)
            seg_count = len(self._segments)
            if self._segments:
                oldest = self._segments[0][0]
                newest = time.monotonic() if self._current_seg_start is not None else self._segments[-1][1]
                buffered_seconds = round(min(float(self._max_buffer_seconds()), max(0.0, newest - oldest)), 1)
            elif self._current_seg_start is not None and self._current_seg_chunks:
                buffered_seconds = round(max(0.0, time.monotonic() - self._current_seg_start), 1)
            else:
                buffered_seconds = 0.0

        a_bytes = self.audio_engine.get_buffer_bytes()
        total_bytes = v_bytes + a_bytes

        best_enc = self.active_encoder
        if not best_enc or best_enc == "auto":
            best_enc, _ = detect_best_hw_encoder()

        return {
            "is_running": self.is_running,
            "status": self.status,
            "last_error": self.last_error,
            "buffered_seconds": buffered_seconds,
            "segment_count": seg_count,
            "buffer_mb": round(total_bytes / (1024 * 1024), 2),
            "max_buffer_seconds": self._max_buffer_seconds(),
            "current_game": game_watcher.current_game,
            "current_game_pid": game_watcher.current_game_pid,
            "is_game_focused": game_watcher.is_game_focused,
            "source": self.current_source,
            "capture_backend": self.capture_backend,
            "encoder": best_enc,
            "resolution": self.current_resolution,
            "aspect_mode": config_mgr.get("aspect_mode", "stretch_16_9"),
            "audio_mode": self.audio_engine.audio_mode,
            "game_capture_mode": self.audio_engine.game_capture_mode,
            "game_audio_source": config_mgr.get("game_audio_source", "active_game"),
            "audio_mode_label": self.audio_engine.get_audio_mode_label(),
            "process_loopback_ok": self.audio_engine.process_loopback_ok,
            "discord_detected": self.audio_engine.discord_detected,
            "audio_error": self.audio_engine.last_error,
            "effective_language": resolve_effective_language(),
        }

    def _evict_old_segments_locked(self, now_mono):
        max_sec = float(self._max_buffer_seconds())
        cutoff = now_mono - max_sec
        while self._segments and self._segments[0][1] < cutoff:
            self._segments.popleft()

    def _ingest_mpegts_stream(self, proc, stop_local_event):
        """Read 188-byte MPEG-TS packets from FFmpeg stdout and build clean 2s IDR keyframe segments."""
        PKT_SIZE = 188
        READ_SIZE = PKT_SIZE * 128  # 24064 bytes
        leftover = b""
        pat_pkt = None
        pmt_pkt = None
        pmt_pid = 0x1000
        seen_first_keyframe = False
        seg_buf = bytearray()
        seg_start = None
        total_packets = 0

        stdout = proc.stdout
        while self.is_running and not self._stop_event.is_set() and not stop_local_event.is_set():
            data = stdout.read(READ_SIZE)
            if not data:
                break

            buf = leftover + data
            # Re-align to 0x47 sync byte if needed
            if buf and buf[0] != 0x47:
                idx = buf.find(b"\x47")
                if idx < 0:
                    leftover = b""
                    continue
                buf = buf[idx:]

            usable_len = (len(buf) // PKT_SIZE) * PKT_SIZE
            leftover = buf[usable_len:]
            if usable_len == 0:
                continue

            mv = memoryview(buf)[:usable_len]
            now_mono = time.monotonic()

            for off in range(0, usable_len, PKT_SIZE):
                if mv[off] != 0x47:
                    continue
                total_packets += 1
                pid = ((mv[off + 1] & 0x1F) << 8) | mv[off + 2]
                afc = (mv[off + 3] >> 4) & 0x03

                if pid == 0x0000:
                    pat_pkt = bytes(mv[off:off + PKT_SIZE])
                    # Extract PMT PID from PAT payload if present
                    if (afc & 1) and len(pat_pkt) >= 18:
                        p_off = 4
                        if afc & 2:
                            p_off += 1 + pat_pkt[4]
                        if p_off < 170:
                            ptr_field = pat_pkt[p_off]
                            sec_start = p_off + 1 + ptr_field
                            if sec_start + 12 < PKT_SIZE:
                                # First program entry starts at sec_start + 8
                                prog_num = (pat_pkt[sec_start + 8] << 8) | pat_pkt[sec_start + 9]
                                cand_pid = ((pat_pkt[sec_start + 10] & 0x1F) << 8) | pat_pkt[sec_start + 11]
                                if prog_num != 0 and cand_pid > 0:
                                    pmt_pid = cand_pid
                    continue

                if pid == pmt_pid:
                    pmt_pkt = bytes(mv[off:off + PKT_SIZE])
                    continue

                if pid == 0x0011:
                    # SDT packet, skip or keep with stream
                    continue

                is_keyframe = False
                if (afc & 2) and mv[off + 4] > 0 and (mv[off + 5] & 0x40):
                    is_keyframe = True

                pkt_bytes = bytes(mv[off:off + PKT_SIZE])

                if is_keyframe:
                    if not seen_first_keyframe:
                        seen_first_keyframe = True
                        seg_start = now_mono
                        seg_buf = bytearray()
                        if pat_pkt:
                            seg_buf.extend(pat_pkt)
                        if pmt_pkt:
                            seg_buf.extend(pmt_pkt)
                        seg_buf.extend(pkt_bytes)
                        with self._buffer_lock:
                            self._current_seg_start = seg_start
                            self._current_seg_chunks = [bytes(seg_buf)]
                        self.status = "running"
                    elif seg_start is not None and (now_mono - seg_start) >= 1.85:
                        # Seal completed 2-second keyframe segment
                        sealed = bytes(seg_buf)
                        with self._buffer_lock:
                            self._segments.append((seg_start, now_mono, sealed))
                            self._evict_old_segments_locked(now_mono)
                            seg_start = now_mono
                            seg_buf = bytearray()
                            if pat_pkt:
                                seg_buf.extend(pat_pkt)
                            if pmt_pkt:
                                seg_buf.extend(pmt_pkt)
                            seg_buf.extend(pkt_bytes)
                            self._current_seg_start = seg_start
                            self._current_seg_chunks = [bytes(seg_buf)]
                    else:
                        seg_buf.extend(pkt_bytes)
                elif seen_first_keyframe:
                    seg_buf.extend(pkt_bytes)

            if seen_first_keyframe and seg_buf:
                with self._buffer_lock:
                    self._current_seg_chunks = [bytes(seg_buf)]

        # Seal trailing segment on resolution switch / restart so nothing is lost
        if seen_first_keyframe and seg_start is not None and len(seg_buf) > PKT_SIZE * 4:
            end_m = time.monotonic()
            with self._buffer_lock:
                self._segments.append((seg_start, end_m, bytes(seg_buf)))
                self._evict_old_segments_locked(end_m)
                self._current_seg_start = None
                self._current_seg_chunks = []

        return total_packets

    def _capture_supervisor(self):
        """Manage primary ddagrab capture with automatic WGC / MSS fallback and <0.3s resolution-change restart."""
        ensure_interactive_desktop()

        # Decide whether to try ddagrab first
        ddagrab_ok, ddagrab_reason = probe_ddagrab_works(timeout_sec=2.0)
        try_ddagrab = ddagrab_ok

        while self.is_running and not self._stop_event.is_set() and not _APP_SHUTTING_DOWN.is_set():
            # Respect "only_record_in_game" setting
            if config_mgr.get("only_record_in_game", False) and not game_watcher.is_game_focused:
                self.status = "running"
                self.current_source = "Oyun Bekleniyor (Uyku Modu)"
                time.sleep(0.5)
                continue

            fps = min(max(int(config_mgr.get("fps", 60)), 30), 120)
            res_cfg = config_mgr.get("resolution", "1080p")
            aspect_mode = config_mgr.get("aspect_mode", "stretch_16_9")
            enc_choice = config_mgr.get("hw_encoder", "auto")
            enc_params, chosen_enc = get_ffmpeg_encoder_params(enc_choice, target_fps=fps)
            self.active_encoder = chosen_enc

            if try_ddagrab:
                ok_packets, err_msg = self._run_ddagrab_session(fps, res_cfg, aspect_mode, enc_params)
                if not self.is_running or self._stop_event.is_set():
                    break
                if ok_packets > 0:
                    # Likely a CS2 16:9 <-> 4:3 mode change! Restart cleanly in 0.25s keeping buffer segments!
                    time.sleep(0.25)
                    continue
                else:
                    # ddagrab failed at runtime -> permanently fall back to WGC / MSS for this session
                    try_ddagrab = False
                    if err_msg:
                        print(f"[ReplayBuffer] ddagrab fallback ({err_msg}) -> switching to WGC/MSS")

            # Fallback capture: Windows Graphics Capture (WGC) or MSS with constant-rate paced feeder
            if WindowsCapture is not None:
                ok_packets, err_msg = self._run_paced_capture_session("wgc", fps, res_cfg, aspect_mode, enc_params)
                if not self.is_running or self._stop_event.is_set():
                    break
                if ok_packets > 0:
                    time.sleep(0.25)
                    continue
                if err_msg:
                    print(f"[ReplayBuffer] WGC restart/fallback ({err_msg})")

            if mss is not None:
                ok_packets, err_msg = self._run_paced_capture_session("mss", fps, res_cfg, aspect_mode, enc_params)
                if not self.is_running or self._stop_event.is_set():
                    break
                if ok_packets > 0:
                    time.sleep(0.25)
                    continue
                self.status = "error"
                self.last_error = f"Ekran yakalama hatası: {err_msg or 'Bilinmeyen hata'}"
                time.sleep(1.0)
            else:
                self.status = "error"
                self.last_error = f"Hiçbir yakalama motoru başlatılamadı (ddagrab: {ddagrab_reason})"
                time.sleep(2.0)

    def _run_ddagrab_session(self, fps, res_cfg, aspect_mode, enc_params):
        """Run native GPU ddagrab capture directly inside FFmpeg."""
        screen_w, screen_h = get_primary_screen_size()
        vf, tw, th = build_video_filter(screen_w, screen_h, res_cfg, aspect_mode)
        self.capture_backend = "ddagrab"
        self.current_source = f"GPU Direct (ddagrab • {tw}x{th})"
        self.current_resolution = f"{tw}x{th}"

        filter_complex = f"ddagrab=framerate={fps}:dup_frames=1,hwdownload,format=bgra,{vf}"
        cmd = [
            FFMPEG_BIN, "-y", "-hide_banner", "-v", "error",
            "-filter_complex", filter_complex,
            *enc_params,
            "-f", "mpegts",
            "-mpegts_flags", "+pat_pmt_at_frames+resend_headers",
            "-flush_packets", "1",
            "pipe:1",
        ]

        stop_local = threading.Event()
        stderr_lines = []
        proc = silent_popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self._capture_proc = proc

        def _drain_err():
            try:
                for line in iter(proc.stderr.readline, b""):
                    txt = line.decode("utf-8", errors="ignore").strip()
                    if txt:
                        stderr_lines.append(txt)
            except Exception:
                pass

        err_thread = threading.Thread(target=_drain_err, daemon=True)
        err_thread.start()

        pkts = self._ingest_mpegts_stream(proc, stop_local)
        self._stop_active_capture_handles()
        err_thread.join(timeout=0.5)
        err_msg = " | ".join(stderr_lines[-3:]) if stderr_lines else None
        return pkts, err_msg

    def _run_paced_capture_session(self, backend, fps, res_cfg, aspect_mode, enc_params):
        """Constant-FPS paced capture via Windows Graphics Capture (WGC) or MSS.
        Repeats the last captured frame when screen is static to guarantee 0 timestamp drift,
        and restarts automatically within 0.3s if resolution changes (e.g. CS2 4:3 Alt+Tab).
        """
        screen_w, screen_h = get_primary_screen_size()
        vf, tw, th = build_video_filter(screen_w, screen_h, res_cfg, aspect_mode)

        self.capture_backend = backend
        self.current_resolution = f"{tw}x{th}"
        self.current_source = (
            f"Windows Graphics Capture ({tw}x{th})"
            if backend == "wgc"
            else f"MSS Sabit-FPS Yakalama ({tw}x{th})"
        )

        # Cap raw pipe FPS at 60 for WGC/MSS stability while keeping 0 drift
        pipe_fps = min(max(int(fps), 30), 60)
        frame_interval = 1.0 / float(pipe_fps)

        cmd = [
            FFMPEG_BIN, "-y", "-hide_banner", "-v", "error",
            "-f", "rawvideo",
            "-pix_fmt", "bgra",
            "-s", f"{screen_w}x{screen_h}",
            "-r", str(pipe_fps),
            "-i", "pipe:0",
            "-vf", vf,
            *enc_params,
            "-f", "mpegts",
            "-mpegts_flags", "+pat_pmt_at_frames+resend_headers",
            "-flush_packets", "1",
            "pipe:1",
        ]

        stop_local = threading.Event()
        res_changed = threading.Event()
        stderr_lines = []

        proc = silent_popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self._capture_proc = proc

        def _drain_err():
            try:
                for line in iter(proc.stderr.readline, b""):
                    txt = line.decode("utf-8", errors="ignore").strip()
                    if txt:
                        stderr_lines.append(txt)
            except Exception:
                pass

        err_thread = threading.Thread(target=_drain_err, daemon=True)
        err_thread.start()

        # Latest frame buffer shared between capture source & constant-rate paced feeder
        expected_bytes = screen_w * screen_h * 4
        frame_lock = threading.Lock()
        latest_frame = [None]

        # Seed initial frame via MSS if available so feeder starts immediately even on static screen
        if mss is not None:
            try:
                with mss.MSS() as sct:
                    mon = sct.monitors[1]
                    if mon["width"] == screen_w and mon["height"] == screen_h:
                        shot = sct.grab(mon)
                        if len(shot.raw) == expected_bytes:
                            latest_frame[0] = bytes(shot.raw)
            except Exception:
                pass

        def _paced_feeder():
            next_tick = time.perf_counter()
            while (
                self.is_running
                and not self._stop_event.is_set()
                and not stop_local.is_set()
                and not res_changed.is_set()
                and not _APP_SHUTTING_DOWN.is_set()
            ):
                now = time.perf_counter()
                sleep_dur = next_tick - now
                if sleep_dur > 0.002:
                    time.sleep(min(sleep_dur, 0.02))
                    continue
                elif sleep_dur > 0:
                    time.sleep(0.001)

                # Advance deadline without spiraling if temporarily stalled
                next_tick += frame_interval
                if next_tick < now - (frame_interval * 3):
                    next_tick = now + frame_interval

                with frame_lock:
                    buf = latest_frame[0]
                if buf is None:
                    continue
                try:
                    if proc.stdin and proc.poll() is None:
                        proc.stdin.write(buf)
                    else:
                        break
                except Exception:
                    break

            # Close stdin to let FFmpeg flush its trailing MPEG-TS segment cleanly
            try:
                if proc.stdin:
                    proc.stdin.close()
            except Exception:
                pass

        feeder_thread = threading.Thread(target=_paced_feeder, name="PacedFrameFeeder", daemon=True)
        feeder_thread.start()

        source_thread = None
        if backend == "wgc":
            try:
                cap = WindowsCapture(cursor_capture=True, draw_border=False, monitor_index=1)

                @cap.event
                def on_frame_arrived(frame, ctrl):
                    if not self.is_running or self._stop_event.is_set() or stop_local.is_set():
                        ctrl.stop()
                        return
                    if frame.width != screen_w or frame.height != screen_h:
                        # Resolution switched (e.g. CS2 16:9 <-> 4:3)! Trigger clean 0.25s restart
                        res_changed.set()
                        ctrl.stop()
                        return
                    fb = frame.frame_buffer
                    raw = fb.tobytes() if hasattr(fb, "tobytes") else bytes(fb)
                    if len(raw) == expected_bytes:
                        with frame_lock:
                            latest_frame[0] = raw

                @cap.event
                def on_closed():
                    res_changed.set()

                self._video_feeder_ctrl = cap.start_free_threaded()
            except Exception as e:
                stop_local.set()
                self._stop_active_capture_handles()
                feeder_thread.join(timeout=1.0)
                return 0, f"WGC init error: {e}"
        else:
            def _mss_loop():
                ensure_interactive_desktop()
                with mss.MSS() as sct:
                    while (
                        self.is_running
                        and not self._stop_event.is_set()
                        and not stop_local.is_set()
                        and not res_changed.is_set()
                        and not _APP_SHUTTING_DOWN.is_set()
                    ):
                        t0 = time.perf_counter()
                        try:
                            cur_w, cur_h = get_primary_screen_size()
                            if cur_w != screen_w or cur_h != screen_h:
                                res_changed.set()
                                break
                            mon = {"left": 0, "top": 0, "width": screen_w, "height": screen_h}
                            shot = sct.grab(mon)
                            if len(shot.raw) == expected_bytes:
                                with frame_lock:
                                    latest_frame[0] = bytes(shot.raw)
                        except Exception:
                            pass
                        elapsed = time.perf_counter() - t0
                        rem = frame_interval - elapsed
                        if rem > 0.002:
                            time.sleep(rem)

            source_thread = threading.Thread(target=_mss_loop, name="MssCaptureThread", daemon=True)
            source_thread.start()

        # Ingest MPEG-TS segments until exit or resolution change
        pkts = self._ingest_mpegts_stream(proc, stop_local)

        stop_local.set()
        self._stop_active_capture_handles()
        feeder_thread.join(timeout=1.0)
        if source_thread:
            source_thread.join(timeout=1.0)
        err_thread.join(timeout=0.5)

        err_msg = " | ".join(stderr_lines[-3:]) if stderr_lines else None
        return pkts, err_msg

    def _finalize_clip_mux(
        self,
        raw_v_data,
        tracks,
        clip_start_mono,
        clip_end_mono,
        duration_sec,
        game_name,
        custom_title,
        clip_id,
        clip_filename,
        clip_full_path,
        safe_game_folder,
        thumb_filename,
        thumb_full_path,
        notify_on_error=False,
    ):
        """Stage 2 (Async/Sync): FFmpeg 4-track MP4 mux, thumbnail, ffprobe, and library registration."""
        ok, mux_err = mux_multitrack_mp4(raw_v_data, tracks, clip_full_path)
        if not ok:
            self.last_error = tr_py("err_clip_mux", err=mux_err)
            if notify_on_error:
                NoFocusOSD.show(tr_py("osd_clip_error_title"), str(mux_err)[:60])
            return {"success": False, "error": self.last_error}

        silent_run(
            [FFMPEG_BIN, "-y", "-ss", "00:00:00.250", "-i", clip_full_path, "-frames:v", "1", "-q:v", "3", thumb_full_path],
            timeout=8,
        )

        info = probe_media_info(clip_full_path)
        real_dur = round(max(0.5, clip_end_mono - clip_start_mono), 1)
        real_res = self.current_resolution or config_mgr.get("resolution", "1080p")
        try:
            fmt_dur = float(info.get("format", {}).get("duration", 0))
            if fmt_dur > 0:
                real_dur = round(fmt_dur, 1)
            for st in info.get("streams", []):
                if st.get("codec_type") == "video" and st.get("width") and st.get("height"):
                    real_res = f"{st['width']}x{st['height']}"
                    break
        except Exception:
            pass

        file_size_mb = round(os.path.getsize(clip_full_path) / (1024 * 1024), 2)
        title = custom_title or f"{game_name} — Son {int(round(real_dur))}s Klibi"

        clip_meta = {
            "id": clip_id,
            "title": title,
            "game": game_name,
            "filename": clip_filename,
            "rel_path": f"Clips/{safe_game_folder}/{clip_filename}",
            "full_path": clip_full_path,
            "thumb_rel_path": f"Thumbnails/{thumb_filename}",
            "thumb_full_path": thumb_full_path,
            "duration": real_dur,
            "size_mb": file_size_mb,
            "resolution": real_res,
            "fps": int(config_mgr.get("fps", 60)),
            "aspect_mode": config_mgr.get("aspect_mode", "stretch_16_9"),
            "created_at": int(time.time()),
            "favorite": False,
            "tags": [game_name.lower(), f"{int(round(real_dur))}s"],
            "is_trimmed": False,
            "audio_tracks": ["mix", "game", "discord", "mic"],
            "has_separate_discord": bool(tracks.get("has_separate_discord", False)),
        }

        library_mgr.add_clip(clip_meta)
        return {"success": True, "clip": clip_meta}

    def save_clip(self, duration_sec=None, game_name=None, custom_title=None, wait_for_finish=True):
        """Two-stage instant clip capture:
          Stage 1 (<20ms): Snapshot RAM video segments & aligned audio, trigger audio cue + OSD immediately.
          Stage 2 (Async when wait_for_finish=False): FFmpeg 4-track MP4 mux & library add in background.
        NEVER synthesizes fake video — returns transparent error dict if buffer/encoder is not ready.
        """
        t_snap_start = time.perf_counter()

        if not FFMPEG_BIN:
            self.status = "degraded"
            self.last_error = "FFmpeg bulunamadı, klip kaydedilemedi."
            return {"success": False, "error": self.last_error}

        if duration_sec is None:
            duration_sec = config_mgr.get("default_clip_seconds", 30)
        duration_sec = min(max(float(duration_sec), 1.0), 120.0)

        if not game_name:
            game_name = game_watcher.current_game or "Genel_Oyun"

        # For synchronous UI/test trigger only, allow brief warmup if buffer just started
        if wait_for_finish:
            wait_start = time.monotonic()
            while self.is_running and (time.monotonic() - wait_start) < 2.2:
                with self._buffer_lock:
                    has_data = bool(self._segments) or (
                        self._current_seg_start is not None and bool(self._current_seg_chunks)
                    )
                if has_data:
                    break
                time.sleep(0.1)

        now_mono = time.monotonic()
        cutoff = now_mono - duration_sec

        # Stage 1: Instant lock-guarded RAM snapshot (<20ms)
        with self._buffer_lock:
            all_segs = list(self._segments)
            if self._current_seg_start is not None and self._current_seg_chunks:
                cur_bytes = b"".join(self._current_seg_chunks)
                if len(cur_bytes) > 188 * 4:
                    all_segs.append((self._current_seg_start, now_mono, cur_bytes))

        if not all_segs:
            err = self.last_error or tr_py("err_buffer_empty")
            self.last_error = err
            if not wait_for_finish:
                NoFocusOSD.show(tr_py("osd_clip_failed_title"), tr_py("osd_clip_empty_sub"))
            return {"success": False, "error": err}

        selected = [s for s in all_segs if s[1] >= cutoff]
        if not selected:
            selected = all_segs

        clip_start_mono = selected[0][0]
        clip_end_mono = selected[-1][1]
        raw_v_data = b"".join(s[2] for s in selected)

        first_sync = raw_v_data.find(b"\x47")
        if first_sync > 0:
            raw_v_data = raw_v_data[first_sync:]

        tracks = self.audio_engine.extract_aligned_tracks(clip_start_mono, clip_end_mono)

        # Output paths
        safe_game_folder = "".join([c for c in game_name if c.isalnum() or c in (" ", "_", "-")]).strip()
        if not safe_game_folder:
            safe_game_folder = "Genel_Oyun"
        game_dir = os.path.join(CLIPS_DIR, safe_game_folder)
        os.makedirs(game_dir, exist_ok=True)

        timestamp_str = time.strftime("%Y%m%d_%H%M%S")
        clip_filename = f"{safe_game_folder}_{timestamp_str}_{int(duration_sec)}s.mp4"
        clip_full_path = os.path.join(game_dir, clip_filename)

        clip_id = f"clip_{timestamp_str}_{int(time.time() * 1000) % 1000}_{safe_game_folder.lower()}"
        thumb_filename = f"{clip_id}.jpg"
        thumb_full_path = os.path.join(THUMBNAILS_DIR, thumb_filename)

        # Instant feedback BEFORE waiting for FFmpeg mux (<20ms perceived latency!)
        play_audio_cue()
        NoFocusOSD.show(tr_py("osd_clip_saved_title"), tr_py("osd_clip_saved_sub", game=game_name))
        snapshot_ms = round((time.perf_counter() - t_snap_start) * 1000.0, 2)

        mux_args = (
            raw_v_data,
            tracks,
            clip_start_mono,
            clip_end_mono,
            duration_sec,
            game_name,
            custom_title,
            clip_id,
            clip_filename,
            clip_full_path,
            safe_game_folder,
            thumb_filename,
            thumb_full_path,
        )

        if wait_for_finish:
            res = self._finalize_clip_mux(*mux_args, notify_on_error=False)
            res["snapshot_ms"] = snapshot_ms
            return res

        # Stage 2: Background async mux thread so hotkey returns in <20ms!
        t = threading.Thread(
            target=self._finalize_clip_mux,
            args=(*mux_args, True),
            name=f"AsyncMux-{clip_id}",
            daemon=True,
        )
        t.start()
        return {
            "success": True,
            "pending": True,
            "snapshot_ms": snapshot_ms,
            "clip_id": clip_id,
            "game": game_name,
            "full_path": clip_full_path,
        }


replay_engine = ReplayBufferEngine()


# -----------------------------------------------------------------------------
# 13. LIVE AUDIO TRACK EXTRACTION, SMART MIX EXPORT, LOSSLESS TRIM & COMPRESSOR
# -----------------------------------------------------------------------------
def get_or_extract_audio_track(clip_id, track_name):
    """Extract a single audio track (mix/game/discord/mic) as lossless cached .m4a."""
    if track_name not in TRACK_INDEX_MAP:
        return None, "Invalid track name"
    clip = library_mgr.get_clip(clip_id)
    if not clip or not os.path.exists(clip.get("full_path", "")):
        return None, "Clip not found"
    if not FFMPEG_BIN:
        return None, "FFmpeg missing"

    src_path = clip["full_path"]
    stream_idx = TRACK_INDEX_MAP[track_name]

    # Verify source has this stream index
    info = probe_media_info(src_path)
    audio_streams = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
    if stream_idx >= len(audio_streams):
        return None, f"Track '{track_name}' not present in clip"

    os.makedirs(AUDIO_CACHE_DIR, exist_ok=True)
    safe_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(clip_id))
    cache_path = os.path.join(AUDIO_CACHE_DIR, f"{safe_id}_{track_name}.m4a")

    if os.path.exists(cache_path) and os.path.getmtime(cache_path) >= os.path.getmtime(src_path) and os.path.getsize(cache_path) > 256:
        return cache_path, None

    cmd = [
        FFMPEG_BIN, "-y", "-hide_banner", "-v", "error",
        "-i", src_path,
        "-map", f"0:a:{stream_idx}",
        "-c:a", "copy",
        "-movflags", "+faststart",
        cache_path,
    ]
    proc = silent_run(cmd, timeout=15)
    if not proc or proc.returncode != 0 or not os.path.exists(cache_path):
        return None, "Audio track extraction failed"
    return cache_path, None


def _build_audio_selection_ffmpeg_args(
    src_path,
    include_game=True,
    include_discord=True,
    include_mic=True,
    preserve_all_if_all_selected=False,
    force_aac_reencode=False,
):
    """Build FFmpeg -filter_complex / -map / -c:a arguments for selected audio tracks.
    Returns (ffmpeg_args_list, is_lossless_audio, out_tracks_meta).
    """
    info = probe_media_info(src_path)
    audio_streams = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
    n_audio = len(audio_streams)

    if n_audio == 0:
        return ["-map", "0:v:0", "-an"], True, []

    # Legacy single-track clip
    if n_audio < 4:
        if not include_game and not include_discord and not include_mic:
            return ["-map", "0:v:0", "-an"], True, []
        codec_args = ["-c:a", "aac", "-b:a", "128k"] if force_aac_reencode else ["-c:a", "copy"]
        return ["-map", "0:v:0", "-map", "0:a:0", *codec_args], not force_aac_reencode, ["mix"]

    # Multi-track 4-stream clip: 0=Full Mix, 1=Game, 2=Discord, 3=Mic
    selected = []
    if include_game:
        selected.append(("game", 1))
    if include_discord:
        selected.append(("discord", 2))
    if include_mic:
        selected.append(("mic", 3))

    if len(selected) == 0:
        return ["-map", "0:v:0", "-an"], True, []

    if len(selected) == 3:
        if preserve_all_if_all_selected and not force_aac_reencode:
            return ["-map", "0:v:0", "-map", "0:a", "-c:a", "copy"], True, ["mix", "game", "discord", "mic"]
        codec_args = ["-c:a", "aac", "-b:a", "128k"] if force_aac_reencode else ["-c:a", "copy"]
        return ["-map", "0:v:0", "-map", "0:a:0", *codec_args], not force_aac_reencode, ["mix"]

    if len(selected) == 1:
        # SINGLE TRACK SELECTED (e.g. Game only -> Discord & Mic excluded):
        # 100% lossless zero-reencode stream copy!
        name, idx = selected[0]
        codec_args = ["-c:a", "aac", "-b:a", "128k"] if force_aac_reencode else ["-c:a", "copy"]
        return ["-map", "0:v:0", "-map", f"0:a:{idx}", *codec_args], not force_aac_reencode, [name]

    # MULTIPLE SUBSET (e.g. Game + Mic with Discord OFF): mix cleanly with soft limiter (zero crackling)
    inputs_str = "".join(f"[0:a:{idx}]" for _, idx in selected)
    fc = (
        f"{inputs_str}amix=inputs={len(selected)}:duration=longest:normalize=0,"
        f"alimiter=limit=0.92:attack=5:release=50[aout]"
    )
    bitrate = "128k" if force_aac_reencode else "192k"
    return [
        "-filter_complex", fc,
        "-map", "0:v:0",
        "-map", "[aout]",
        "-c:a", "aac", "-b:a", bitrate,
    ], False, [name for name, _ in selected]


def export_with_audio_mix(
    clip_id,
    include_game=True,
    include_discord=True,
    include_mic=True,
    copy_clipboard=True,
    output_path=None,
):
    """Export a clip with only the chosen audio channels (lossless copy for single channel, amix for subset)."""
    if not FFMPEG_BIN:
        return {"success": False, "error": "FFmpeg bulunamadı"}

    clip = library_mgr.get_clip(clip_id)
    if not clip or not os.path.exists(clip.get("full_path", "")):
        return {"success": False, "error": "Clip not found"}

    src_path = clip["full_path"]
    tags = []
    if include_game:
        tags.append("game")
    if include_discord:
        tags.append("discord")
    if include_mic:
        tags.append("mic")
    suffix = "_".join(tags) if tags else "muted"

    if output_path:
        dest_path = output_path
        os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    else:
        dest_name = f"{Path(src_path).stem}_mix_{suffix}.mp4"
        dest_path = os.path.join(EXPORTS_DIR, dest_name)

    audio_args, is_lossless, out_tracks = _build_audio_selection_ffmpeg_args(
        src_path,
        include_game=include_game,
        include_discord=include_discord,
        include_mic=include_mic,
        preserve_all_if_all_selected=False,
        force_aac_reencode=False,
    )

    cmd = [
        FFMPEG_BIN, "-y", "-hide_banner", "-v", "error",
        "-i", src_path,
        *audio_args,
        "-c:v", "copy",
        "-movflags", "+faststart",
        dest_path,
    ]
    proc = silent_run(cmd, timeout=30)
    if not proc or proc.returncode != 0 or not os.path.exists(dest_path):
        err = (proc.stderr if proc else "") or "Export failed"
        return {"success": False, "error": err}

    copied = False
    if copy_clipboard:
        copied = copy_file_to_clipboard(dest_path)

    return {
        "success": True,
        "path": dest_path,
        "filename": os.path.basename(dest_path),
        "size_mb": round(os.path.getsize(dest_path) / (1024 * 1024), 2),
        "lossless_audio": is_lossless,
        "included_tracks": out_tracks,
        "copied_to_clipboard": copied,
    }


class LosslessTrimmer:
    @staticmethod
    def trim(
        clip_id,
        start_sec,
        end_sec,
        overwrite=False,
        mute_mic=False,
        include_game=True,
        include_discord=True,
        include_mic=True,
    ):
        """Trim video cleanly while honoring Game/Discord/Mic track toggles."""
        if not FFMPEG_BIN:
            return {"success": False, "error": "FFmpeg bulunamadı"}

        clip = library_mgr.get_clip(clip_id)
        if not clip or not os.path.exists(clip["full_path"]):
            return {"success": False, "error": "Clip not found"}

        src_path = clip["full_path"]
        start_f = max(0.0, float(start_sec))
        end_f = float(end_sec)
        duration = end_f - start_f
        if duration <= 0:
            return {"success": False, "error": "Invalid time range"}

        if mute_mic:
            include_mic = False

        orig_dir = os.path.dirname(src_path)
        base_stem = Path(src_path).stem
        trimmed_name = f"{base_stem}_trim_{int(start_f)}s_{int(end_f)}s.mp4"
        dest_path = os.path.join(EXPORTS_DIR if not overwrite else orig_dir, trimmed_name)

        audio_args, _, out_tracks = _build_audio_selection_ffmpeg_args(
            src_path,
            include_game=include_game,
            include_discord=include_discord,
            include_mic=include_mic,
            preserve_all_if_all_selected=True,
            force_aac_reencode=False,
        )

        cmd = [
            FFMPEG_BIN, "-y", "-hide_banner", "-v", "error",
            "-ss", str(start_f),
            "-to", str(end_f),
            "-i", src_path,
            *audio_args,
            "-c:v", "copy",
            "-movflags", "+faststart",
            dest_path,
        ]
        proc = silent_run(cmd, timeout=30)

        if not proc or proc.returncode != 0 or not os.path.exists(dest_path):
            return {"success": False, "error": (proc.stderr if proc else "") or "Trim processing failed"}

        new_thumb = os.path.join(THUMBNAILS_DIR, f"{Path(dest_path).stem}.jpg")
        silent_run(
            [FFMPEG_BIN, "-y", "-ss", "00:00:00.250", "-i", dest_path, "-frames:v", "1", "-q:v", "3", new_thumb],
            timeout=8,
        )

        new_size_mb = round(os.path.getsize(dest_path) / (1024 * 1024), 2)
        multi_preserved = len(out_tracks) == 4

        if overwrite:
            try:
                os.remove(src_path)
                os.rename(dest_path, src_path)
                _invalidate_audio_cache_for_clip(clip_id)
                clip["size_mb"] = new_size_mb
                clip["duration"] = round(duration, 1)
                clip["is_trimmed"] = True
                clip["audio_tracks"] = out_tracks
                clip["has_separate_discord"] = bool(multi_preserved and clip.get("has_separate_discord", False))
                library_mgr.save_index()
                return {"success": True, "clip": clip, "mode": "overwritten"}
            except Exception as e:
                return {"success": False, "error": str(e)}

        safe_game_tag = "".join([c for c in clip.get("game", "clip").lower() if c.isalnum() or c in ("_", "-")])
        new_id = f"trim_{time.strftime('%Y%m%d_%H%M%S')}_{int(time.time() * 1000) % 1000}_{safe_game_tag}"
        new_meta = {
            "id": new_id,
            "title": f"{clip.get('title', 'Klip')} (Kırpılmış {int(round(duration))}s)",
            "game": clip.get("game", "Genel_Oyun"),
            "filename": trimmed_name,
            "rel_path": f"Exports/{trimmed_name}",
            "full_path": dest_path,
            "thumb_rel_path": f"Thumbnails/{Path(new_thumb).name}",
            "thumb_full_path": new_thumb,
            "duration": round(duration, 1),
            "size_mb": new_size_mb,
            "resolution": clip.get("resolution", "1920x1080"),
            "fps": clip.get("fps", 60),
            "created_at": int(time.time()),
            "favorite": False,
            "tags": ["trimmed", clip.get("game", "").lower()],
            "is_trimmed": True,
            "audio_tracks": out_tracks,
            "has_separate_discord": bool(multi_preserved and clip.get("has_separate_discord", False)),
        }
        library_mgr.add_clip(new_meta)
        return {"success": True, "clip": new_meta, "mode": "new"}


class DiscordCompressor:
    @staticmethod
    def compress(
        clip_id,
        target_mb=10,
        include_game=True,
        include_discord=True,
        include_mic=True,
    ):
        """Compress clip strictly under target_mb with chosen audio tracks & copy to clipboard."""
        if not FFMPEG_BIN:
            return {"success": False, "error": "FFmpeg bulunamadı"}

        clip = library_mgr.get_clip(clip_id)
        if not clip or not os.path.exists(clip["full_path"]):
            return {"success": False, "error": "Clip not found"}

        src_path = clip["full_path"]
        duration = float(clip.get("duration", 30))
        if duration <= 0:
            duration = 30.0

        # Leave ~10% headroom for container overhead + audio
        target_kbps = max(250, int((float(target_mb) * 0.90 * 8192) / duration - 128))
        dest_name = f"{Path(src_path).stem}_discord_{int(target_mb)}MB.mp4"
        dest_path = os.path.join(EXPORTS_DIR, dest_name)

        best_enc, _ = detect_best_hw_encoder()
        if best_enc == "nvenc":
            enc = [
                "-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr",
                "-b:v", f"{target_kbps}k", "-maxrate", f"{target_kbps}k", "-bufsize", f"{target_kbps * 2}k",
                "-pix_fmt", "yuv420p",
            ]
        elif best_enc == "qsv":
            enc = ["-c:v", "h264_qsv", "-preset", "veryfast", "-b:v", f"{target_kbps}k", "-pix_fmt", "yuv420p"]
        elif best_enc == "amf":
            enc = ["-c:v", "h264_amf", "-b:v", f"{target_kbps}k", "-pix_fmt", "yuv420p"]
        else:
            enc = [
                "-c:v", "libx264", "-preset", "veryfast",
                "-b:v", f"{target_kbps}k", "-maxrate", f"{target_kbps}k", "-bufsize", f"{target_kbps * 2}k",
                "-pix_fmt", "yuv420p",
            ]

        audio_args, _, out_tracks = _build_audio_selection_ffmpeg_args(
            src_path,
            include_game=include_game,
            include_discord=include_discord,
            include_mic=include_mic,
            preserve_all_if_all_selected=False,
            force_aac_reencode=True,
        )

        cmd = [
            FFMPEG_BIN, "-y", "-hide_banner", "-v", "error",
            "-i", src_path,
            *audio_args,
            *enc,
            "-movflags", "+faststart",
            dest_path,
        ]
        proc = silent_run(cmd, timeout=60)

        if not proc or proc.returncode != 0 or not os.path.exists(dest_path):
            return {"success": False, "error": (proc.stderr if proc else "") or "Compression failed"}

        copy_file_to_clipboard(dest_path)
        final_size_mb = round(os.path.getsize(dest_path) / (1024 * 1024), 2)
        return {
            "success": True,
            "path": dest_path,
            "filename": dest_name,
            "size_mb": final_size_mb,
            "target_mb": target_mb,
            "included_tracks": out_tracks,
            "copied_to_clipboard": True,
        }


# -----------------------------------------------------------------------------
# 14. SCREENSHOT ENGINE
# -----------------------------------------------------------------------------
def take_game_screenshot():
    """Take instant lossless PNG screenshot of game/screen without alt-tabbing."""
    game_name = game_watcher.current_game or "Genel_Oyun"
    safe_game = "".join([c for c in game_name if c.isalnum() or c in (" ", "_", "-")]).strip() or "Oyun"
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    shot_name = f"Screenshot_{safe_game}_{timestamp}.png"
    dest_path = os.path.join(SCREENSHOTS_DIR, shot_name)

    try:
        from PIL import ImageGrab
        im = ImageGrab.grab(all_screens=True)
        im.save(dest_path, "PNG")
    except Exception:
        if FFMPEG_BIN:
            silent_run(
                [FFMPEG_BIN, "-y", "-f", "gdigrab", "-framerate", "1", "-i", "desktop", "-frames:v", "1", dest_path],
                timeout=8,
            )

    if os.path.exists(dest_path):
        copy_file_to_clipboard(dest_path)
        NoFocusOSD.show(tr_py("osd_screenshot_title"), tr_py("osd_screenshot_sub", game=game_name))
        play_audio_cue()
        return {"success": True, "path": dest_path, "filename": shot_name}
    return {"success": False, "error": "Screenshot failed"}


# -----------------------------------------------------------------------------
# 15. 64-BIT SAFE GLOBAL HOTKEY MANAGER (WIN32 LOW-LEVEL HOOKS + REAL F6 MARKER)
# -----------------------------------------------------------------------------
LRESULT = ctypes.c_ssize_t
HHOOK = wintypes.HANDLE
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class GlobalHotkeyManager:
    """64-bit Windows safe Low-Level Hook for Keyboards & Gaming Mice (Mouse 4 / Mouse 5).
    Includes 0.6s debounce on clip triggers and instant <20ms async clip snapshots.
    """

    CLIP_DEBOUNCE_SEC = 0.6

    def __init__(self, auto_start=True):
        self._hook_thread = None
        self._is_recording = False
        self._recording_target = None
        self._recorded_key = None
        self._stop_event = threading.Event()
        self._last_clip_trigger = 0.0
        self._debounce_lock = threading.Lock()
        if auto_start and sys.platform == "win32":
            self.start_hook_listener()

    def start_hook_listener(self):
        if self._hook_thread and self._hook_thread.is_alive():
            return
        self._stop_event.clear()
        self._hook_thread = threading.Thread(target=self._run_hook_loop, name="Win32GlobalHooks", daemon=True)
        self._hook_thread.start()

    def stop(self):
        self._stop_event.set()

    def start_recording(self, target_action):
        self._is_recording = True
        self._recording_target = target_action
        self._recorded_key = None

    def cancel_recording(self):
        self._is_recording = False
        self._recording_target = None

    def _run_hook_loop(self):
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        # Explicit 64-bit safe ctypes signatures (prevents pointer truncation & access violations!)
        kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        kernel32.GetModuleHandleW.restype = wintypes.HMODULE

        user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
        user32.SetWindowsHookExW.restype = HHOOK

        user32.CallNextHookEx.argtypes = [HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
        user32.CallNextHookEx.restype = LRESULT

        user32.UnhookWindowsHookEx.argtypes = [HHOOK]
        user32.UnhookWindowsHookEx.restype = wintypes.BOOL

        user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
        user32.GetAsyncKeyState.restype = ctypes.c_short

        user32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
        user32.PeekMessageW.restype = wintypes.BOOL

        WH_KEYBOARD_LL = 13
        WH_MOUSE_LL = 14
        WM_KEYDOWN = 0x0100
        WM_SYSKEYDOWN = 0x0104
        WM_XBUTTONDOWN = 0x020B

        def vk_to_string(vk):
            if 0x70 <= vk <= 0x7B:
                return f"F{vk - 0x70 + 1}"
            elif vk == 0x2C:
                return "PrintScreen"
            elif vk == 0x20:
                return "Space"
            elif vk == 0x6A:
                return "Numpad *"
            elif 0x30 <= vk <= 0x39:
                return chr(vk)
            elif 0x41 <= vk <= 0x5A:
                return chr(vk)
            return f"VK_{vk}"

        def keyboard_proc(nCode, wParam, lParam):
            if nCode >= 0 and wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                try:
                    kbd = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                    vk = int(kbd.vkCode)
                    key_name = vk_to_string(vk)

                    is_alt = (user32.GetAsyncKeyState(0x12) & 0x8000) != 0
                    is_ctrl = (user32.GetAsyncKeyState(0x11) & 0x8000) != 0
                    is_shift = (user32.GetAsyncKeyState(0x10) & 0x8000) != 0

                    prefix = ""
                    if is_ctrl and key_name not in ("VK_17", "VK_162", "VK_163"):
                        prefix += "Ctrl+"
                    if is_alt and key_name not in ("VK_18", "VK_164", "VK_165"):
                        prefix += "Alt+"
                    if is_shift and key_name not in ("VK_16", "VK_160", "VK_161"):
                        prefix += "Shift+"

                    full_combo = f"{prefix}{key_name}"

                    if self._is_recording and key_name not in ("VK_16", "VK_17", "VK_18", "VK_160", "VK_161", "VK_162", "VK_163", "VK_164", "VK_165"):
                        config_mgr.set(self._recording_target, full_combo)
                        self._recorded_key = full_combo
                        self._is_recording = False
                        return user32.CallNextHookEx(None, nCode, wParam, lParam)

                    self._dispatch_hotkey(full_combo)
                except Exception:
                    pass

            return user32.CallNextHookEx(None, nCode, wParam, lParam)

        def mouse_proc(nCode, wParam, lParam):
            if nCode >= 0 and wParam == WM_XBUTTONDOWN:
                try:
                    ms = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                    button = (int(ms.mouseData) >> 16) & 0xFFFF
                    btn_name = "Mouse 4" if button == 1 else "Mouse 5"

                    if self._is_recording:
                        config_mgr.set(self._recording_target, btn_name)
                        self._recorded_key = btn_name
                        self._is_recording = False
                    else:
                        self._dispatch_hotkey(btn_name)
                except Exception:
                    pass

            return user32.CallNextHookEx(None, nCode, wParam, lParam)

        kb_callback = HOOKPROC(keyboard_proc)
        ms_callback = HOOKPROC(mouse_proc)

        h_inst = kernel32.GetModuleHandleW(None)
        h_kb = user32.SetWindowsHookExW(WH_KEYBOARD_LL, kb_callback, h_inst, 0)
        h_ms = user32.SetWindowsHookExW(WH_MOUSE_LL, ms_callback, h_inst, 0)

        msg = wintypes.MSG()
        while not self._stop_event.is_set() and not _APP_SHUTTING_DOWN.is_set():
            if user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
            time.sleep(0.01)

        if h_kb:
            user32.UnhookWindowsHookEx(h_kb)
        if h_ms:
            user32.UnhookWindowsHookEx(h_ms)

    def _should_trigger_clip_debounced(self, now_mono=None):
        now = time.monotonic() if now_mono is None else float(now_mono)
        with self._debounce_lock:
            if (now - self._last_clip_trigger) < self.CLIP_DEBOUNCE_SEC:
                return False
            self._last_clip_trigger = now
            return True

    def _dispatch_hotkey(self, combo):
        clip_duration = None
        if combo == config_mgr.get("hotkey_clip_default", "F8"):
            clip_duration = config_mgr.get("default_clip_seconds", 30)
        elif combo == config_mgr.get("hotkey_clip_15s", "F7"):
            clip_duration = 15
        elif combo == config_mgr.get("hotkey_clip_30s", "F9"):
            clip_duration = 30
        elif combo == config_mgr.get("hotkey_clip_60s", "F10"):
            clip_duration = 60

        if clip_duration is not None:
            if not self._should_trigger_clip_debounced():
                return False
            threading.Thread(
                target=replay_engine.save_clip,
                kwargs={"duration_sec": clip_duration, "wait_for_finish": False},
                daemon=True,
            ).start()
            return True

        if combo == config_mgr.get("hotkey_screenshot", "F11"):
            threading.Thread(target=take_game_screenshot, daemon=True).start()
            return True
        elif combo == config_mgr.get("hotkey_mic_toggle", "Alt+M"):
            curr = config_mgr.get("mic_enabled", True)
            config_mgr.set("mic_enabled", not curr)
            state_str = tr_py("state_on") if not curr else tr_py("state_off")
            NoFocusOSD.show(tr_py("osd_mic_title", state=state_str), tr_py("osd_mic_sub"))
            play_audio_cue()
            return True
        return False


hotkey_manager = GlobalHotkeyManager(
    auto_start=(not _IS_HEALTH_CHECK and os.environ.get("REVS_DISABLE_HOTKEYS") != "1")
)


# -----------------------------------------------------------------------------
# 16. SSR THEME INJECTION & HTTP 206 RANGE STREAMING SERVER (PORT 48950)
# -----------------------------------------------------------------------------
def render_ssr_index_html():
    """Render web/index.html with saved lang, data-theme, data-bg-style, theme icon & window.__REVS_BOOT__."""
    base_web = os.path.join(get_resource_dir(), "web")
    html_path = os.path.join(base_web, "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    theme = str(config_mgr.get("theme", "purple") or "purple")
    if theme not in THEME_BG_COLORS:
        theme = "purple"
    bg_style = str(config_mgr.get("bg_style", "aurora") or "aurora")
    if bg_style not in ("aurora", "grid", "hologram", "none"):
        bg_style = "aurora"
    lang_pref = str(config_mgr.get("language", "auto") or "auto").strip().lower()
    if lang_pref not in ("auto", "tr", "en"):
        lang_pref = "auto"
    effective_lang = resolve_effective_language(lang_pref)

    html = re.sub(r'(<html\b[^>]*\blang=")[^"]*(")', rf'\g<1>{effective_lang}\2', html, count=1)
    html = re.sub(r'data-theme="[^"]*"', f'data-theme="{theme}"', html, count=1)
    html = re.sub(r'data-bg-style="[^"]*"', f'data-bg-style="{bg_style}"', html, count=1)
    html = html.replace("app_icon_purple.png", f"app_icon_{theme}.png")

    boot_payload = {
        "config": config_mgr.data,
        "language": lang_pref,
        "effective_language": effective_lang,
        "clips": library_mgr.clips,
        "status": replay_engine.get_status(),
        "library_dir": LIBRARY_DIR,
        "app_version": APP_VERSION,
    }
    safe_json = json.dumps(boot_payload, ensure_ascii=False).replace("</", "<\\/")
    boot_script = f"<script>window.__REVS_BOOT__ = {safe_json};</script>\n</head>"
    if "</head>" in html:
        html = html.replace("</head>", boot_script, 1)
    else:
        html = boot_script + html
    return html.encode("utf-8")


class ClipperRequestHandler(BaseHTTPRequestHandler):
    """Zero-Lag HTTP 206 Partial Content (Range) Streaming Server + SSR Theme Injection."""

    def log_message(self, format, *args):
        pass

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Range")
        self.end_headers()

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        path = url.path

        if path == "/health":
            self._send_json(200, {
                "status": "ok" if FFMPEG_BIN else "degraded",
                "app": APP_NAME,
                "app_id": APP_ID,
                "edition": "Master Edition",
                "version": f"v{APP_VERSION}",
                "port": self.server.server_address[1],
                "library_dir": LIBRARY_DIR,
                "ffmpeg_ok": bool(FFMPEG_BIN),
                "process_loopback_ok": replay_engine.audio_engine.process_loopback_ok,
            })
            return

        if path == "/api/status":
            self._send_json(200, replay_engine.get_status())
            return

        if path == "/api/clips":
            self._send_json(200, library_mgr.clips)
            return

        if path == "/api/config":
            self._send_json(200, config_mgr.data)
            return

        if path == "/api/audio_devices":
            self._send_json(200, get_available_audio_inputs())
            return

        # Stream clip (HTTP 206 Range)
        if path.startswith("/stream/"):
            clip_id = urllib.parse.unquote(path[len("/stream/"):])
            clip = library_mgr.get_clip(clip_id)
            if not clip or not os.path.exists(clip["full_path"]):
                self.send_error(404, "Clip not found")
                return
            self._serve_media_range(clip["full_path"], "video/mp4")
            return

        # Live individual audio track streaming (/audio_track/<clip_id>/<track>, HTTP 206 Range)
        if path.startswith("/audio_track/"):
            rest = path[len("/audio_track/"):].strip("/")
            parts = rest.split("/")
            if len(parts) != 2:
                self.send_error(400, "Invalid audio_track path")
                return
            clip_id = urllib.parse.unquote(parts[0])
            track_name = urllib.parse.unquote(parts[1]).lower()
            m4a_path, err = get_or_extract_audio_track(clip_id, track_name)
            if err or not m4a_path:
                self.send_error(404, err or "Audio track not found")
                return
            self._serve_media_range(m4a_path, "audio/mp4")
            return

        # Thumbnail serve
        if path.startswith("/thumb/"):
            clip_id = urllib.parse.unquote(path[len("/thumb/"):])
            clip = library_mgr.get_clip(clip_id)
            if clip and clip.get("thumb_full_path") and os.path.exists(clip["thumb_full_path"]):
                self._serve_static_file(clip["thumb_full_path"], "image/jpeg")
            else:
                self.send_error(404, "Thumb not found")
            return

        # Web static files (with SSR theme injection on index.html)
        base_web = os.path.join(get_resource_dir(), "web")
        if path == "/" or path == "/index.html":
            body = render_ssr_index_html()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
        elif path == "/style.css":
            self._serve_static_file(os.path.join(base_web, "style.css"), "text/css; charset=utf-8")
        elif path == "/app.js":
            self._serve_static_file(os.path.join(base_web, "app.js"), "application/javascript; charset=utf-8")
        elif path == "/app_icon.png" or path.startswith("/app_icon_"):
            file_name = path.lstrip("/")
            file_path = os.path.join(base_web, file_name)
            if not os.path.exists(file_path):
                file_path = os.path.join(base_web, "app_icon.png")
            self._serve_static_file(file_path, "image/png")
        else:
            local = os.path.join(base_web, path.lstrip("/"))
            if os.path.exists(local) and os.path.isfile(local):
                self._serve_static_file(local, "application/octet-stream")
            else:
                self.send_error(404, "File Not Found")

    def do_POST(self):
        url = urllib.parse.urlparse(self.path)
        path = url.path
        length = int(self.headers.get("Content-Length", 0))
        post_data = {}
        if length > 0:
            raw = self.rfile.read(length)
            try:
                post_data = json.loads(raw.decode("utf-8"))
            except Exception:
                pass

        if path == "/api/trigger_clip":
            sec = post_data.get("duration", config_mgr.get("default_clip_seconds", 30))
            wait = bool(post_data.get("wait_for_finish", True))
            res = replay_engine.save_clip(sec, wait_for_finish=wait)
            self._send_json(200, res)
            return

        elif path == "/api/start_buffer":
            ok = replay_engine.start()
            self._send_json(200, {"success": ok, "status": replay_engine.get_status()})
            return

        elif path == "/api/stop_buffer":
            ok = replay_engine.stop()
            self._send_json(200, {"success": ok, "status": replay_engine.get_status()})
            return

        elif path == "/api/trim":
            res = LosslessTrimmer.trim(
                post_data.get("clip_id"),
                post_data.get("start", 0),
                post_data.get("end", 0),
                overwrite=bool(post_data.get("overwrite", False)),
                mute_mic=bool(post_data.get("mute_mic", False)),
                include_game=bool(post_data.get("include_game", True)),
                include_discord=bool(post_data.get("include_discord", True)),
                include_mic=bool(post_data.get("include_mic", True)),
            )
            self._send_json(200, res)
            return

        elif path == "/api/compress":
            res = DiscordCompressor.compress(
                post_data.get("clip_id"),
                target_mb=post_data.get("target_mb", 10),
                include_game=bool(post_data.get("include_game", True)),
                include_discord=bool(post_data.get("include_discord", True)),
                include_mic=bool(post_data.get("include_mic", True)),
            )
            self._send_json(200, res)
            return

        elif path == "/api/export_audio_mix":
            res = export_with_audio_mix(
                post_data.get("clip_id"),
                include_game=bool(post_data.get("include_game", True)),
                include_discord=bool(post_data.get("include_discord", True)),
                include_mic=bool(post_data.get("include_mic", True)),
                copy_clipboard=bool(post_data.get("copy_clipboard", True)),
            )
            self._send_json(200, res)
            return

        elif path == "/api/toggle_favorite":
            fav = library_mgr.toggle_favorite(post_data.get("clip_id"))
            self._send_json(200, {"success": True, "favorite": fav})
            return

        elif path == "/api/delete_clip":
            ok = library_mgr.delete_clip(post_data.get("clip_id"))
            self._send_json(200, {"success": ok})
            return

        elif path == "/api/rename_clip":
            res = library_mgr.rename_clip(post_data.get("clip_id"), post_data.get("title", ""))
            self._send_json(200, res)
            return

        elif path == "/api/ui_playback":
            active = bool(post_data.get("active", False))
            replay_engine.audio_engine.set_ui_playback_active(active)
            self._send_json(200, {"success": True, "active": active})
            return

        elif path == "/api/copy_clipboard":
            clip = library_mgr.get_clip(post_data.get("clip_id"))
            if clip:
                ok = copy_file_to_clipboard(clip["full_path"])
                self._send_json(200, {"success": ok})
            else:
                self._send_json(404, {"success": False, "error": "Clip not found"})
            return

        elif path == "/api/config":
            prev_src = config_mgr.get("game_audio_source", "active_game")
            config_mgr.update(post_data)
            if config_mgr.get("game_audio_source", "active_game") != prev_src:
                replay_engine.audio_engine.reconcile_now()
            replay_engine.audio_engine.audio_mode_label = replay_engine.audio_engine.get_audio_mode_label()
            self._send_json(200, {
                "success": True,
                "config": config_mgr.data,
                "effective_language": resolve_effective_language(),
            })
            return

        elif path == "/api/screenshot":
            self._send_json(200, take_game_screenshot())
            return

        else:
            self.send_error(404, "Endpoint not found")

    def _serve_media_range(self, file_path, content_type):
        """HTTP 206 Partial Content range server for video/mp4 and audio/mp4 scrubbing."""
        file_size = os.path.getsize(file_path)
        range_header = self.headers.get("Range")

        if not range_header:
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(file_size))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                with open(file_path, "rb") as f:
                    shutil.copyfileobj(f, self.wfile)
            except Exception:
                pass
            return

        try:
            range_val = range_header.strip().split("=")[1]
            parts = range_val.split("-")
            start = int(parts[0]) if parts[0] else 0
            end = int(parts[1]) if parts[1] else file_size - 1
            if start < 0 or start >= file_size:
                self.send_error(416, "Requested Range Not Satisfiable")
                return
            if end >= file_size:
                end = file_size - 1
            content_length = end - start + 1

            self.send_response(206)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
            self.send_header("Content-Length", str(content_length))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

            with open(file_path, "rb") as f:
                f.seek(start)
                remaining = content_length
                chunk_size = 65536
                while remaining > 0 and not _APP_SHUTTING_DOWN.is_set():
                    buf = f.read(min(remaining, chunk_size))
                    if not buf:
                        break
                    self.wfile.write(buf)
                    remaining -= len(buf)
        except Exception:
            pass

    def _serve_static_file(self, file_path, content_type):
        if not os.path.exists(file_path):
            self.send_error(404, "Not Found")
            return
        size = os.path.getsize(file_path)
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(size))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        try:
            with open(file_path, "rb") as f:
                shutil.copyfileobj(f, self.wfile)
        except Exception:
            pass

    def _send_json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)


SERVER_PORTS = [48950, 48951, 48952, 48953, 48954, 0]


def start_local_server(preferred_ports=None):
    """Bind server on port 48950 (or fallback [48951..48954, 0])."""
    candidate_ports = preferred_ports if preferred_ports is not None else SERVER_PORTS
    httpd = None
    active_port = 48950

    class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    for p in candidate_ports:
        try:
            httpd = ThreadedHTTPServer(("127.0.0.1", p), ClipperRequestHandler)
            active_port = httpd.server_address[1]
            break
        except Exception:
            continue

    if not httpd:
        raise RuntimeError("Failed to bind Revs Clipper Studio HTTP server on any port.")

    server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    server_thread.start()
    print(f"[Server] Listening on http://127.0.0.1:{active_port}")
    return httpd, active_port


# -----------------------------------------------------------------------------
# 17. JS API BRIDGE (AppApi)
# -----------------------------------------------------------------------------
class AppApi:
    """PyWebView JavaScript Bridge exposing all Clipper Studio v1.0 operations."""

    def __init__(self, window=None, port=48950):
        self._window = window
        self._port = port

    def set_window(self, win):
        self._window = win

    def get_status(self):
        return replay_engine.get_status()

    def get_clips(self):
        return library_mgr.clips

    def get_config(self):
        return config_mgr.data

    def save_config(self, new_config):
        prev_src = config_mgr.get("game_audio_source", "active_game")
        config_mgr.update(new_config)
        if config_mgr.get("game_audio_source", "active_game") != prev_src:
            replay_engine.audio_engine.reconcile_now()
        replay_engine.audio_engine.audio_mode_label = replay_engine.audio_engine.get_audio_mode_label()
        return {
            "success": True,
            "config": config_mgr.data,
            "effective_language": resolve_effective_language(),
        }

    def start_buffer(self):
        ok = replay_engine.start()
        return {"success": ok, "status": replay_engine.get_status()}

    def stop_buffer(self):
        ok = replay_engine.stop()
        return {"success": ok, "status": replay_engine.get_status()}

    def trigger_clip(self, duration_sec=None, wait_for_finish=True):
        return replay_engine.save_clip(duration_sec, wait_for_finish=wait_for_finish)

    def set_ui_playback_active(self, active=False):
        replay_engine.audio_engine.set_ui_playback_active(bool(active))
        return {"success": True, "active": bool(active)}

    def take_screenshot(self):
        return take_game_screenshot()

    def trim_clip(
        self,
        clip_id,
        start_sec,
        end_sec,
        overwrite=False,
        mute_mic=False,
        include_game=True,
        include_discord=True,
        include_mic=True,
    ):
        return LosslessTrimmer.trim(
            clip_id,
            start_sec,
            end_sec,
            overwrite=overwrite,
            mute_mic=mute_mic,
            include_game=include_game,
            include_discord=include_discord,
            include_mic=include_mic,
        )

    def compress_clip(
        self,
        clip_id,
        target_mb=10,
        include_game=True,
        include_discord=True,
        include_mic=True,
    ):
        return DiscordCompressor.compress(
            clip_id,
            target_mb=target_mb,
            include_game=include_game,
            include_discord=include_discord,
            include_mic=include_mic,
        )

    def export_with_audio_mix(
        self,
        clip_id,
        include_game=True,
        include_discord=True,
        include_mic=True,
        copy_clipboard=True,
    ):
        return export_with_audio_mix(
            clip_id,
            include_game=include_game,
            include_discord=include_discord,
            include_mic=include_mic,
            copy_clipboard=copy_clipboard,
        )

    def toggle_favorite(self, clip_id):
        fav = library_mgr.toggle_favorite(clip_id)
        return {"success": True, "favorite": fav}

    def delete_clip(self, clip_id):
        ok = library_mgr.delete_clip(clip_id)
        return {"success": ok}

    def rename_clip(self, clip_id, new_title):
        return library_mgr.rename_clip(clip_id, new_title)

    def get_audio_devices(self):
        return get_available_audio_inputs()

    def copy_to_clipboard(self, clip_id):
        clip = library_mgr.get_clip(clip_id)
        if clip:
            ok = copy_file_to_clipboard(clip["full_path"])
            return {"success": ok}
        return {"success": False}

    def open_folder(self, folder_type="library"):
        target_dir = LIBRARY_DIR
        if folder_type == "clips":
            target_dir = CLIPS_DIR
        elif folder_type == "exports":
            target_dir = EXPORTS_DIR
        elif folder_type == "screenshots":
            target_dir = SCREENSHOTS_DIR

        try:
            os.startfile(target_dir)
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def start_hotkey_recording(self, hotkey_id):
        hotkey_manager.start_recording(hotkey_id)
        return {"success": True, "action": hotkey_id}

    def cancel_hotkey_recording(self):
        hotkey_manager.cancel_recording()
        return {"success": True}

    def play_audio_cue_test(self):
        play_audio_cue()
        return {"success": True}

    def set_theme(self, theme_name):
        if theme_name in THEME_BG_COLORS:
            config_mgr.set("theme", theme_name)
            return {"success": True, "theme": theme_name}
        return {"success": False}

    def minimize(self):
        if self._window:
            self._window.minimize()

    def toggle_maximize(self):
        if self._window:
            self._window.toggle_fullscreen()

    def close_app(self):
        force_app_shutdown()

    def start_resize(self, direction):
        try:
            user32 = ctypes.windll.user32
            dir_map = {"w": 1, "e": 2, "n": 3, "nw": 4, "ne": 5, "s": 6, "sw": 7, "se": 8}
            hit = dir_map.get(direction.lower(), 8)
            hwnd = user32.GetActiveWindow()
            if hwnd:
                user32.ReleaseCapture()
                user32.SendMessageW(hwnd, 0x0112, 0xF000 + hit, 0)
        except Exception:
            pass


# -----------------------------------------------------------------------------
# 18. STANDARD REVS ECOSYSTEM --health-check CLI (<1s, NO GUI)
# -----------------------------------------------------------------------------
def _check_webview2_installed():
    if sys.platform != "win32":
        return False
    try:
        import winreg
        guid = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
        keys = [
            (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{guid}"),
            (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{guid}"),
            (winreg.HKEY_CURRENT_USER, rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{guid}"),
        ]
        for hive, subkey in keys:
            try:
                with winreg.OpenKey(hive, subkey) as k:
                    pv, _ = winreg.QueryValueEx(k, "pv")
                    if pv:
                        return True
            except OSError:
                continue
    except Exception:
        pass
    return False


def _check_dir_writable(path):
    try:
        os.makedirs(path, exist_ok=True)
        probe = os.path.join(path, f".write_test_{os.getpid()}")
        with open(probe, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(probe)
        return True
    except Exception:
        return False


def run_health_check():
    """Run fast (<1s) parallel headless diagnostics for Revs Hub & CLI verification."""
    issues = []

    ffmpeg_path, ffprobe_path = resolve_ffmpeg_binaries()
    ffmpeg_ok = bool(ffmpeg_path and os.path.isfile(ffmpeg_path))
    ffprobe_ok = bool(ffprobe_path and os.path.isfile(ffprobe_path))
    if not ffmpeg_ok:
        issues.append("ffmpeg_missing")
    if not ffprobe_ok:
        issues.append("ffprobe_missing")

    # Run independent hardware probes concurrently so total latency stays < 1s
    results = {"encoder": "none", "capture_backend": "none", "process_loopback_ok": False, "pl_issue": None}

    def _p_enc():
        if not ffmpeg_ok:
            return
        for cand in ("nvenc", "qsv", "amf", "cpu"):
            if test_encoder_works(cand):
                results["encoder"] = cand
                return

    def _p_cap():
        results["capture_backend"] = detect_capture_backend(run_ddagrab_probe=ffmpeg_ok)

    def _p_audio():
        if wloop is not None:
            try:
                ok, detail = wloop.probe_process_loopback_support()
                results["process_loopback_ok"] = ok
                if not ok:
                    results["pl_issue"] = f"process_loopback_fallback:{detail}"
            except Exception as e:
                results["pl_issue"] = f"process_loopback_error:{e}"
        else:
            results["pl_issue"] = "wasapi_loopback_module_missing"

    threads = [
        threading.Thread(target=_p_enc, daemon=True),
        threading.Thread(target=_p_cap, daemon=True),
        threading.Thread(target=_p_audio, daemon=True),
    ]
    for t in threads:
        t.start()

    webview2_ok = _check_webview2_installed()
    data_dir_writable = _check_dir_writable(APP_SYS_DIR)

    for t in threads:
        t.join(timeout=3.0)

    best_enc = results["encoder"]
    capture_backend = results["capture_backend"]
    process_loopback_ok = results["process_loopback_ok"]

    if best_enc == "none":
        issues.append("no_video_encoder")
    if capture_backend == "none":
        issues.append("no_capture_backend")
    if results["pl_issue"]:
        issues.append(results["pl_issue"])
    if not webview2_ok:
        issues.append("webview2_missing")
    if not data_dir_writable:
        issues.append("data_dir_not_writable")

    critical_failed = (not ffmpeg_ok) or (not data_dir_writable) or (capture_backend == "none") or (best_enc == "none")
    status = "degraded" if critical_failed else "healthy"

    payload = {
        "app_id": APP_ID,
        "name": APP_NAME,
        "version": APP_VERSION,
        "status": status,
        "ffmpeg_ok": ffmpeg_ok,
        "ffmpeg_path": ffmpeg_path,
        "ffprobe_ok": ffprobe_ok,
        "encoder": best_enc,
        "capture_backend": capture_backend,
        "process_loopback_ok": process_loopback_ok,
        "webview2_ok": webview2_ok,
        "data_dir_writable": data_dir_writable,
        "data_dir": APP_SYS_DIR,
        "library_dir": LIBRARY_DIR,
        "issues": issues,
    }
    return payload


# -----------------------------------------------------------------------------
# 19. SINGLE INSTANCE CLEANUP & MAIN DESKTOP ENTRY POINT
# -----------------------------------------------------------------------------
def _cleanup_previous_zombie_instance():
    try:
        my_pid = os.getpid()
        if os.path.isfile(INSTANCE_LOCK_FILE):
            try:
                with open(INSTANCE_LOCK_FILE, "r", encoding="utf-8") as f:
                    old_data = json.load(f)
                old_pid = int(old_data.get("pid") or 0)
                if sys.platform == "win32" and old_pid > 0 and old_pid != my_pid:
                    chk = silent_run(
                        ["tasklist", "/FI", f"PID eq {old_pid}", "/FO", "CSV", "/NH"],
                        capture_output=True,
                        text=False,
                        timeout=3,
                    )
                    out_txt = (chk.stdout or b"").decode("utf-8", errors="ignore").lower() if chk else ""
                    if "revs_clipper" in out_txt:
                        silent_run(["taskkill", "/F", "/T", "/PID", str(old_pid)], timeout=3)
                        time.sleep(0.1)
            except Exception:
                pass
        with open(INSTANCE_LOCK_FILE, "w", encoding="utf-8") as f:
            json.dump({"pid": my_pid, "ts": time.time()}, f)
    except Exception:
        pass


def main():
    global _MAIN_WINDOW

    if "--health-check" in sys.argv:
        report = run_health_check()
        print(json.dumps(report, ensure_ascii=False, indent=2))
        sys.exit(0)

    _cleanup_previous_zombie_instance()
    library_mgr.ensure_starter_sample_clip()

    print("=" * 70)
    print(f" {APP_NAME} v{APP_VERSION} — Master Edition (V)")
    print(" Ecosystem: Revs Media (R) - Revs Novel (E) - Revs Clipper (V)")
    print(" 4:3 Stretched GPU Capture • WASAPI Process Loopback Multi-Track Audio")
    print("=" * 70)

    replay_engine.start()
    httpd, port = start_local_server()
    api = AppApi(port=port)

    try:
        import webview
    except ImportError:
        print("[Error] pywebview is not installed. Please install via: pip install pywebview")
        sys.exit(1)

    saved_theme = str(config_mgr.get("theme", "purple") or "purple")
    bg_hex = THEME_BG_COLORS.get(saved_theme, "#0C0A14")
    app_url = f"http://127.0.0.1:{port}/index.html"

    window = webview.create_window(
        title=f"{APP_NAME} v{APP_VERSION} — Master Edition",
        url=app_url,
        js_api=api,
        width=1280,
        height=800,
        min_size=(980, 640),
        frameless=True,
        easy_drag=False,
        background_color=bg_hex,
    )
    _MAIN_WINDOW = window
    api.set_window(window)

    def on_closed():
        force_app_shutdown()

    window.events.closed += on_closed

    try:
        webview.start(gui="edgechromium", debug=False)
    except Exception as e:
        print(f"[WebView Fallback] {e}")
        try:
            webview.start(debug=False)
        except Exception:
            pass
    finally:
        force_app_shutdown()


if __name__ == "__main__":
    main()
