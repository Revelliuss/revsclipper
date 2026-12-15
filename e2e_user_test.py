# -*- coding: utf-8 -*-
"""
========================================================================================
Revs Clipper Studio v1.0 — Master Edition (V)
Playwright E2E User Verification Test + Visual Screenshots & Report
========================================================================================
Validates in real Chromium at BOTH 1280x800 and 2560x1440 in BOTH Neon Purple & OLED:
  1. Zero horizontal overflow (scrollWidth <= innerWidth) across all 4 tabs
  2. Zero JS console errors & zero uncaught page errors
  3. First-frame OLED theme via SSR (data-theme="oled", rgb(0, 0, 0) bg)
  4. Studio Player live multi-track audio mixer (Oyun / Discord / Mikrofon) & Trim
  5. Settings persistence (game_audio_source & aspect_mode)
  6. Saves screenshots to e2e_reports/screenshots/ and summary to e2e_reports/report.md
"""

import os
import re
import sys
import time
import tempfile
from playwright.sync_api import sync_playwright

# Isolate data & library directories BEFORE importing main
_TMP_ROOT = tempfile.TemporaryDirectory(prefix="revs_clipper_e2e_")
os.environ["REVS_CLIPPER_DATA_DIR"] = os.path.join(_TMP_ROOT.name, "data")
os.environ["REVS_CLIPPER_LIBRARY_DIR"] = os.path.join(_TMP_ROOT.name, "library")
os.environ["REVS_DISABLE_HOTKEYS"] = "1"
os.environ["REVS_DISABLE_OSD"] = "1"
os.environ["REVS_SKIP_STARTER_CLIP"] = "1"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_DIR = os.path.join(BASE_DIR, "e2e_reports")
SHOTS_DIR = os.path.join(REPORT_DIR, "screenshots")
os.makedirs(SHOTS_DIR, exist_ok=True)

sys.path.insert(0, BASE_DIR)
import main  # noqa: E402


def run_e2e():
    print("\n" + "=" * 72)
    print(" >>> REVS CLIPPER STUDIO v1.0 — PLAYWRIGHT E2E & VISUAL REPORT <<<")
    print("=" * 72)

    main.library_mgr.ensure_starter_sample_clip()
    assert len(main.library_mgr.clips) >= 1, "Starter multi-track demo clip failed to generate"

    httpd, port = main.start_local_server(preferred_ports=[0])
    url = f"http://127.0.0.1:{port}/index.html"

    errors = []
    report_rows = []
    saved_shots = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)

            for vw, vh in [(1280, 800), (2560, 1440)]:
                for theme_id, bg_style in [("purple", "aurora"), ("oled", "none")]:
                    tag = f"{vw}x{vh}_{theme_id}"
                    print(f"\n[{tag}] Verifying SSR theme, 4 tabs, mixer, settings & screenshots...")

                    main.config_mgr.set("language", "tr")
                    main.config_mgr.set("theme", theme_id)
                    main.config_mgr.set("bg_style", bg_style)

                    context = browser.new_context(viewport={"width": vw, "height": vh})
                    page = context.new_page()

                    console_errors = []
                    page_errors = []
                    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                    page.on("pageerror", lambda exc: page_errors.append(str(exc)))

                    page.goto(url, wait_until="domcontentloaded")

                    # 1. First-frame SSR theme check
                    first_theme = page.evaluate("document.documentElement.getAttribute('data-theme')")
                    first_bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
                    has_boot = page.evaluate("Boolean(window.__REVS_BOOT__ && window.__REVS_BOOT__.config)")
                    assert first_theme == theme_id, f"[{tag}] Expected data-theme='{theme_id}', got '{first_theme}'"
                    assert has_boot, f"[{tag}] window.__REVS_BOOT__ missing"
                    if theme_id == "oled":
                        assert first_bg == "rgb(0, 0, 0)", f"[{tag}] Expected OLED rgb(0, 0, 0), got {first_bg}"

                    page.wait_for_load_state("networkidle")

                    # 2. Capture & verify 0px overflow on all 4 tabs
                    # Tab 1: Kliplerim (Hero Showcase + Sidebar Buffer Card + Studio Dock)
                    page.click("#nav-klipler")
                    page.wait_for_timeout(200)
                    assert page.is_visible("#latest-clip-hero"), f"[{tag}] Hero showcase not visible"
                    assert page.is_visible("#studio-dock-bar"), f"[{tag}] Studio dock bar not visible"
                    assert page.is_visible("#sidebar-buffer-card"), f"[{tag}] Sidebar buffer card not visible"
                    ov1 = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                    dock_ov = page.evaluate(
                        "(() => { const el = document.getElementById('studio-dock-bar'); return el ? Math.ceil(el.scrollWidth - el.clientWidth) : 0; })()"
                    )
                    assert ov1 <= 0, f"[{tag}] Overflow on Kliplerim: {ov1}px"
                    assert dock_ov <= 0, f"[{tag}] Dock bar overflow: {dock_ov}px"
                    s1 = f"{tag}_1_klipler.png"
                    page.screenshot(path=os.path.join(SHOTS_DIR, s1))
                    saved_shots.append(s1)

                    # Tab 2: Stüdyo Oynatıcı + Draggable Trim Handles + Live Audio Mixer
                    page.click('.clip-item[data-id="starter_demo_multitrack"] .clip-media')
                    page.wait_for_timeout(280)
                    assert page.is_visible("#player-audio-mixer"), f"[{tag}] Live Audio Mixer not visible"
                    assert page.is_visible("#btn-mix-game")
                    assert page.is_visible("#btn-mix-discord")
                    assert page.is_visible("#btn-mix-mic")
                    assert page.is_visible("#trim-handle-in"), f"[{tag}] Draggable Trim In handle not visible"
                    assert page.is_visible("#trim-handle-out"), f"[{tag}] Draggable Trim Out handle not visible"
                    assert page.locator("#ctrl-btn-bookmark").count() == 0, "Legacy Marker button still present!"
                    ov2 = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                    assert ov2 <= 0, f"[{tag}] Overflow on Oynatıcı: {ov2}px"

                    # Toggle Discord OFF to showcase active/muted mixer contrast in screenshot too
                    page.click("#btn-mix-discord")
                    page.wait_for_timeout(150)
                    assert page.inner_text("#pill-mix-discord").strip() == "KAPALI"
                    assert page.evaluate("document.getElementById('studio-video').muted") is True
                    s2 = f"{tag}_2_oynatici.png"
                    page.screenshot(path=os.path.join(SHOTS_DIR, s2))
                    saved_shots.append(s2)

                    # Run real Trim + Dock Mic Toggle + Settings persistence on 1280x800 purple pass
                    if vw == 1280 and theme_id == "purple":
                        before_count = len(main.library_mgr.clips)
                        # Test direct mouse drag on #trim-handle-in
                        in_box = page.locator("#trim-handle-in").bounding_box()
                        bar_box = page.locator("#timeline-seek-wrap").bounding_box()
                        if in_box and bar_box:
                            page.mouse.move(in_box["x"] + in_box["width"] / 2, in_box["y"] + in_box["height"] / 2)
                            page.mouse.down()
                            page.mouse.move(bar_box["x"] + bar_box["width"] * 0.18, in_box["y"] + in_box["height"] / 2, steps=5)
                            page.mouse.up()
                            page.wait_for_timeout(120)
                            dragged_in = page.input_value("#trim-in-time")
                            assert dragged_in != "00:00.0", f"Drag on trim-handle-in did not update trim-in-time (got {dragged_in})"

                        page.evaluate("(() => { const v = document.getElementById('studio-video'); v.currentTime = 0.5; })()")
                        page.click("#btn-set-trim-in")
                        page.evaluate("(() => { const v = document.getElementById('studio-video'); v.currentTime = 2.5; })()")
                        page.click("#btn-set-trim-out")
                        page.click("#btn-do-trim-new")
                        page.wait_for_function(
                            "() => document.querySelectorAll('#btn-do-trim-new:not([disabled])').length === 1",
                            timeout=15000,
                        )
                        page.wait_for_timeout(350)
                        assert len(main.library_mgr.clips) == before_count + 1, "Trimmed clip not saved"

                        # Test Studio Dock Mic quick toggle
                        orig_mic = bool(main.config_mgr.get("mic_enabled", True))
                        page.click("#dock-ch-mic")
                        page.wait_for_timeout(180)
                        assert bool(main.config_mgr.get("mic_enabled")) != orig_mic, "Dock mic toggle did not persist"
                        page.click("#dock-ch-mic")
                        page.wait_for_timeout(180)
                        assert bool(main.config_mgr.get("mic_enabled")) == orig_mic, "Dock mic toggle did not restore"

                    # Tab 3: Kayıt & Tampon
                    page.click("#nav-tampon")
                    page.wait_for_timeout(200)
                    ov3 = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                    assert ov3 <= 0, f"[{tag}] Overflow on Tampon: {ov3}px"
                    s3 = f"{tag}_3_tampon.png"
                    page.screenshot(path=os.path.join(SHOTS_DIR, s3))
                    saved_shots.append(s3)

                    # Tab 4: Ayarlar (Vertical Category Nav + Segmented Buttons)
                    page.click("#nav-ayarlar")
                    page.wait_for_timeout(160)
                    page.click(".settings-tab-btn[data-subtab='subtab-audio']")
                    page.wait_for_timeout(160)
                    ov4 = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                    assert ov4 <= 0, f"[{tag}] Overflow on Ayarlar: {ov4}px"
                    s4 = f"{tag}_4_ayarlar.png"
                    page.screenshot(path=os.path.join(SHOTS_DIR, s4))
                    saved_shots.append(s4)

                    if vw == 1280 and theme_id == "purple":
                        page.click("#seg-game-audio-source .seg-btn[data-value='all_except_discord']")
                        page.wait_for_timeout(160)
                        assert main.config_mgr.get("game_audio_source") == "all_except_discord"
                        page.click("#seg-game-audio-source .seg-btn[data-value='active_game']")
                        page.wait_for_timeout(160)
                        assert main.config_mgr.get("game_audio_source") == "active_game"

                        page.click(".settings-tab-btn[data-subtab='subtab-encoder']")
                        page.wait_for_timeout(140)
                        page.click("#seg-aspect-mode .seg-btn[data-value='original']")
                        page.wait_for_timeout(160)
                        assert main.config_mgr.get("aspect_mode") == "original"
                        page.click("#seg-aspect-mode .seg-btn[data-value='stretch_16_9']")
                        page.wait_for_timeout(160)
                        assert main.config_mgr.get("aspect_mode") == "stretch_16_9"

                    assert len(console_errors) == 0, f"[{tag}] Console errors: {console_errors}"
                    assert len(page_errors) == 0, f"[{tag}] Page errors: {page_errors}"

                    report_rows.append((tag, first_bg, max(ov1, ov2, ov3, ov4), len(console_errors), len(page_errors), "PASS"))
                    print(f"  [OK] {tag}: bg={first_bg}, max_overflow={max(ov1,ov2,ov3,ov4)}px, 0 console/page errors, 4 shots saved")
                    context.close()

            # -----------------------------------------------------------------
            # ENGLISH (EN) MODE E2E VERIFICATION AT 1280x800 & 2560x1440
            # Verifies live zero-reload switch to EN, 0px overflow, 0 JS errors,
            # and ZERO untranslated Turkish chars (excluding 'Türkçe' & clip/game names)
            # -----------------------------------------------------------------
            tr_char_re = re.compile(r"[ğĞşŞıİöÖüÜçÇ]")
            allowed_dynamic_ids = {
                "hero-clip-title", "hero-clip-game", "player-clip-title", "player-game-badge",
                "titlebar-game-text", "sidebar-game-name", "dock-game-name", "diag-game-name",
                "setting-library-path",
            }
            for vw, vh in [(1280, 800), (2560, 1440)]:
                tag = f"{vw}x{vh}_en"
                print(f"\n[{tag}] Verifying live switch to English (en), 0px overflow & zero untranslated TR chars...")
                main.config_mgr.set("language", "tr")
                main.config_mgr.set("theme", "purple")
                main.config_mgr.set("bg_style", "aurora")

                context = browser.new_context(viewport={"width": vw, "height": vh})
                page = context.new_page()
                console_errors = []
                page_errors = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda exc: page_errors.append(str(exc)))

                page.goto(url, wait_until="networkidle")

                # Switch to English live via Settings -> Language segmented button (zero reload!)
                page.click("#nav-ayarlar")
                page.wait_for_timeout(140)
                page.click("#seg-language .seg-btn[data-value='en']")
                page.wait_for_timeout(240)
                assert page.evaluate("document.documentElement.getAttribute('lang')") == "en", f"[{tag}] <html lang> not updated to 'en'"
                assert main.config_mgr.get("language") == "en", f"[{tag}] language='en' not persisted"

                def assert_no_tr_chars(view_label):
                    leaks = page.evaluate(
                        """(excludedIds) => {
                            const ex = new Set(excludedIds);
                            const out = [];
                            const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                            let n;
                            while ((n = walker.nextNode())) {
                                const txt = (n.nodeValue || '').trim();
                                if (!txt) continue;
                                const el = n.parentElement;
                                if (!el) continue;
                                const style = getComputedStyle(el);
                                if (style.display === 'none' || style.visibility === 'hidden') continue;
                                if (el.offsetWidth === 0 && el.offsetHeight === 0) continue;
                                // Skip native 'Türkçe' language selector button & clip/game name elements
                                if (txt === 'Türkçe') continue;
                                if (el.closest('#seg-language .seg-btn[data-value="tr"]')) continue;
                                if (el.closest('.clip-heading, .badge-tag, .hero-clip-title, .hero-game-chip, .player-title-text')) continue;
                                if (el.id && ex.has(el.id)) continue;
                                if (el.tagName === 'OPTION' && el.value !== 'all' && el.value !== 'auto') continue;
                                if (/[ğĞşŞıİöÖüÜçÇ]/.test(txt)) {
                                    out.push({ tag: el.tagName, id: el.id || '', cls: el.className || '', txt });
                                }
                            }
                            return out;
                        }""",
                        list(allowed_dynamic_ids),
                    )
                    assert not leaks, f"[{tag}/{view_label}] Untranslated Turkish characters found in EN mode: {leaks}"

                max_en_ov = 0
                # Check all 5 Settings subtabs in EN
                for subtab in ("subtab-themes", "subtab-audio", "subtab-encoder", "subtab-hotkeys", "subtab-storage"):
                    page.click(f".settings-tab-btn[data-subtab='{subtab}']")
                    page.wait_for_timeout(120)
                    ov = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                    assert ov <= 0, f"[{tag}] Overflow on Settings/{subtab}: {ov}px"
                    max_en_ov = max(max_en_ov, ov)
                    assert_no_tr_chars(f"settings:{subtab}")

                # Check Kliplerim (My Clips) in EN
                page.click("#nav-klipler")
                page.wait_for_timeout(160)
                ov = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert ov <= 0, f"[{tag}] Overflow on My Clips: {ov}px"
                max_en_ov = max(max_en_ov, ov)
                assert_no_tr_chars("my_clips")

                # Check Studio Player + Live Audio Mixer in EN
                page.click('.clip-item[data-id="starter_demo_multitrack"] .clip-media')
                page.wait_for_timeout(240)
                assert page.inner_text("#pill-mix-game").strip() == "ON"
                ov = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert ov <= 0, f"[{tag}] Overflow on Studio Player: {ov}px"
                max_en_ov = max(max_en_ov, ov)
                assert_no_tr_chars("studio_player")

                # Check Capture & Buffer Center in EN
                page.click("#nav-tampon")
                page.wait_for_timeout(160)
                ov = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert ov <= 0, f"[{tag}] Overflow on Capture & Buffer: {ov}px"
                max_en_ov = max(max_en_ov, ov)
                assert_no_tr_chars("capture_buffer")

                # Also verify SSR directly loads in English on fresh page reload
                page.reload(wait_until="networkidle")
                assert page.evaluate("document.documentElement.getAttribute('lang')") == "en"
                assert page.evaluate("window.__REVS_BOOT__ && window.__REVS_BOOT__.effective_language") == "en"

                assert len(console_errors) == 0, f"[{tag}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{tag}] Page errors: {page_errors}"
                report_rows.append((tag, "en (SSR+Live)", max_en_ov, len(console_errors), len(page_errors), "PASS"))
                print(f"  [OK] {tag}: lang=en verified across all tabs & 5 settings subtabs, max_overflow={max_en_ov}px, 0 TR leaks, 0 errors")
                context.close()

            browser.close()

        # Write e2e_reports/report.md
        md_lines = [
            "# Revs Clipper Studio v1.0 — Playwright E2E Visual Report",
            "",
            f"- **Generated:** `{time.strftime('%Y-%m-%d %H:%M:%S')}`",
            f"- **Total Screenshots:** `{len(saved_shots)}` (`e2e_reports/screenshots/`)",
            "- **Checked Viewports:** `1280x800`, `2560x1440`",
            "- **Checked Themes:** `purple` (Neon Mor), `oled` (OLED Siyah)",
            "",
            "## Matrix Summary",
            "",
            "| Scenario | First-Frame BG | Max Horizontal Overflow | Console Errors | Page Errors | Status |",
            "|---|---|---:|---:|---:|---|",
        ]
        for tag, bg, ov, ce, pe, st in report_rows:
            md_lines.append(f"| `{tag}` | `{bg}` | `{ov}px` | `{ce}` | `{pe}` | **{st}** |")

        md_lines.extend(["", "## Captured Screenshots", ""])
        for s in saved_shots:
            md_lines.append(f"- `screenshots/{s}`")

        with open(os.path.join(REPORT_DIR, "report.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(md_lines) + "\n")

    except Exception as e:
        errors.append(str(e))
        print(f" [FAIL] E2E Error: {e}")
    finally:
        try:
            httpd.shutdown()
            httpd.server_close()
        except Exception:
            pass
        try:
            _TMP_ROOT.cleanup()
        except Exception:
            pass

    if errors:
        print("\n [FAILURE] Playwright E2E test failed!")
        return 1
    print(f"\n [SUCCESS] ALL PLAYWRIGHT E2E CHECKS PASSED ({len(saved_shots)} screenshots + report.md generated)!")
    return 0


if __name__ == "__main__":
    sys.exit(run_e2e())
