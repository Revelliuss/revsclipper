# -*- coding: utf-8 -*-
r"""
========================================================================================
Revs Clipper Studio v0.1 — Master Edition
Ecosystem Multi-Theme Icon Generator for Official Master 'V' Logo
Matching 'Revs Media Studio (R)' & 'Revs Novel Studio (E)'
========================================================================================
Generates:
  - app_icon.png, app_icon.ico (Default Neon Purple)
  - app_icon_purple.png
  - app_icon_cyan.png
  - app_icon_oled.png
  - app_icon_emerald.png
  - app_icon_crimson.png
  - app_icon_sakura.png
  - app_icon_blue.png
  - app_icon_amber.png
(Both in root and in web/ folder)
"""

import os
import sys
import numpy as np
from PIL import Image

THEME_HUES = {
    'purple':  None,    # Original official master artwork
    'cyan':    135,     # ~190 deg
    'oled':    'desat', # Monochromatic high-contrast OLED
    'emerald': 105,     # ~150 deg
    'crimson': 245,     # ~345 deg
    'sakura':  230,     # ~325 deg
    'blue':    155,     # ~220 deg
    'amber':   28,      # ~40 deg
}

def load_master_logo(base_dir="."):
    """Find and load master logo artwork from assets/logo_master.jpg with fallback paths."""
    candidates = []
    meipass = getattr(sys, '_MEIPASS', None)
    if meipass:
        candidates.append(os.path.join(meipass, "assets", "logo_master.jpg"))
        candidates.append(os.path.join(meipass, "logo_master.jpg"))
    if base_dir:
        candidates.append(os.path.join(base_dir, "assets", "logo_master.jpg"))
        candidates.append(os.path.join(base_dir, "logo_master.jpg"))
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidates.append(os.path.join(script_dir, "assets", "logo_master.jpg"))
    candidates.append(os.path.join(os.getcwd(), "assets", "logo_master.jpg"))

    for p in candidates:
        if os.path.exists(p):
            return Image.open(p)
    raise FileNotFoundError(f"Master logo not found in candidate paths: {candidates}")

def cutout_transparent_master(im_master):
    """
    Removes white JPEG background outside squircle with subpixel anti-aliasing
    and applies edge defringing against purple border to eliminate any white fringing.
    """
    arr = np.array(im_master.convert("RGB")).astype(np.float32)
    
    # Distance from white (255, 255, 255)
    dist = np.max(255.0 - arr, axis=2)
    
    # Smooth subpixel alpha transition
    alpha = np.clip((dist - 15.0) / 60.0, 0.0, 1.0)
    
    # Edge defringing: replace RGB along fractional alpha border with border purple
    border_purple = np.array([122, 43, 196], dtype=np.float32)
    rgb = arr.copy()
    mask_edge = (alpha > 0.0) & (alpha < 1.0)
    for c in range(3):
        rgb[:, :, c] = np.where(mask_edge, border_purple[c], rgb[:, :, c])
    
    rgba = np.dstack([rgb, alpha * 255.0]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")

def generate_all_icons(output_dir=".", skip_if_exists=False):
    os.makedirs(output_dir, exist_ok=True)
    web_dir = os.path.join(output_dir, "web")
    os.makedirs(web_dir, exist_ok=True)

    # Fast skip check if already generated
    if skip_if_exists:
        all_exist = True
        for t in THEME_HUES:
            if not os.path.exists(os.path.join(output_dir, f"app_icon_{t}.png")) or \
               not os.path.exists(os.path.join(web_dir, f"app_icon_{t}.png")):
                all_exist = False
                break
        if all_exist and os.path.exists(os.path.join(output_dir, "app_icon.ico")) and \
           os.path.exists(os.path.join(output_dir, "app_icon.png")):
            return

    # Load master and create transparent RGBA
    base_dir = os.path.dirname(os.path.abspath(__file__))
    im_master = load_master_logo(base_dir)
    master_rgba = cutout_transparent_master(im_master)

    hsv = master_rgba.convert("HSV")
    h_chan, s_chan, v_chan = hsv.split()
    h_arr = np.array(h_chan, dtype=np.float32)
    s_arr = np.array(s_chan, dtype=np.float32)
    v_arr = np.array(v_chan, dtype=np.float32)
    a_arr = np.array(master_rgba.split()[3])

    for theme_name, target_h in THEME_HUES.items():
        if target_h is None:
            t_rgba = master_rgba
        elif target_h == 'desat':
            # Monochromatic OLED
            s_desat = np.where(s_arr > 20, s_arr * 0.1, s_arr).astype(np.uint8)
            new_hsv = Image.merge('HSV', (h_chan, Image.fromarray(s_desat), v_chan))
            t_rgb = new_hsv.convert('RGB')
            t_rgba = Image.merge('RGBA', (*t_rgb.split(), Image.fromarray(a_arr)))
        else:
            new_h = np.where(s_arr > 35, target_h, h_arr).astype(np.uint8)
            new_hsv = Image.merge('HSV', (Image.fromarray(new_h), s_chan, v_chan))
            t_rgb = new_hsv.convert('RGB')
            t_rgba = Image.merge('RGBA', (*t_rgb.split(), Image.fromarray(a_arr)))

        # High quality Lanczos downscale to standard 256x256
        t_256 = t_rgba.resize((256, 256), Image.Resampling.LANCZOS)

        themed_png_root = os.path.join(output_dir, f"app_icon_{theme_name}.png")
        themed_png_web = os.path.join(web_dir, f"app_icon_{theme_name}.png")
        t_256.save(themed_png_root, "PNG")
        t_256.save(themed_png_web, "PNG")

        if theme_name == "purple":
            default_png = os.path.join(output_dir, "app_icon.png")
            default_web_png = os.path.join(web_dir, "app_icon.png")
            default_ico = os.path.join(output_dir, "app_icon.ico")
            t_256.save(default_png, "PNG")
            t_256.save(default_web_png, "PNG")
            
            # Multi-resolution ICO: 256, 128, 64, 48, 32, 24, 16
            ico_sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)]
            t_256.save(default_ico, format="ICO", sizes=ico_sizes)

    print(f"[IconGenerator] Generated all 8 official 'V' themed icons + ICO in {output_dir} and {web_dir}")

def generate_v_icon(output_dir=".", skip_if_exists=False):
    generate_all_icons(output_dir, skip_if_exists=skip_if_exists)

if __name__ == "__main__":
    force = "--force" in sys.argv or "-f" in sys.argv
    generate_all_icons(".", skip_if_exists=not force)
