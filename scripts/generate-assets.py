#!/usr/bin/env python3
"""Generate crisp, original Fluent-inspired N3xOS "Horizon" branding assets."""

from __future__ import annotations

import io
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "generated"


def save_if_changed(img: Image.Image, path: Path, **kwargs) -> None:
    """Write PNG only when bytes differ, so rebuilding does not dirty the
    tree with identical generated assets (PNG encoding is deterministic
    for a given Pillow version; a real pixel/encoder change still writes)."""
    buf = io.BytesIO()
    img.save(buf, format="PNG", **kwargs)
    data = buf.getvalue()
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def write_text_if_changed(path: Path, text: str) -> None:
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")

LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0EA5E9"/>
      <stop offset="52%" stop-color="#0078D4"/>
      <stop offset="100%" stop-color="#4F46E5"/>
    </linearGradient>
    <linearGradient id="tileA" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="#E0F2FE" stop-opacity="0.90"/>
    </linearGradient>
    <linearGradient id="tileB" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#BAE6FD" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="#7DD3FC" stop-opacity="0.85"/>
    </linearGradient>
  </defs>
  <rect x="14" y="14" width="228" height="228" rx="54" fill="url(#bgGrad)"/>
  <rect x="18" y="18" width="220" height="220" rx="50" fill="none" stroke="#FFFFFF" stroke-opacity="0.24" stroke-width="3"/>
  <!-- Stylized geometric N3 Fluent quad-ribbon mark -->
  <path d="M62 184 V72 C62 66 67 62 73 62 H90 C95 62 99 65 102 69 L154 146 V72 C154 66 159 62 165 62 H184 C190 62 194 66 194 72 V184 C194 190 190 194 184 194 H167 C162 194 158 191 155 187 L102 110 V184 C102 190 98 194 92 194 H73 C67 194 62 190 62 184 Z" fill="url(#tileA)"/>
  <circle cx="174" cy="82" r="14" fill="url(#tileB)"/>
</svg>
"""

START_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="g1" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#0078D4"/>
    </linearGradient>
    <linearGradient id="g2" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#60A5FA"/>
      <stop offset="100%" stop-color="#4F46E5"/>
    </linearGradient>
  </defs>
  <rect x="6" y="6" width="24" height="24" rx="6" fill="url(#g1)"/>
  <rect x="34" y="6" width="24" height="24" rx="6" fill="#0EA5E9" fill-opacity="0.92"/>
  <rect x="6" y="34" width="24" height="24" rx="6" fill="#0284C7" fill-opacity="0.92"/>
  <rect x="34" y="34" width="24" height="24" rx="6" fill="url(#g2)"/>
  <path d="M20 44 V20 L44 44 V20" fill="none" stroke="#FFFFFF" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def draw_logo_png(size: int, padding_ratio: float = 0.06) -> Image.Image:
    """Render high-res supersampled N3xOS emblem with rounded Fluent tile + N mark."""
    ss = 4
    s = size * ss
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    nx = xx / max(s - 1, 1)
    ny = yy / max(s - 1, 1)

    # Diagonal gradient from cyan-blue (#0EA5E9) -> Fluent blue (#0078D4) -> indigo (#4F46E5)
    t = np.clip(0.55 * nx + 0.45 * ny, 0.0, 1.0)
    r = np.where(t < 0.5, 14 + (0 - 14) * (t * 2.0), 0 + (79 - 0) * ((t - 0.5) * 2.0))
    g = np.where(t < 0.5, 165 + (120 - 165) * (t * 2.0), 120 + (70 - 120) * ((t - 0.5) * 2.0))
    b = np.where(t < 0.5, 233 + (212 - 233) * (t * 2.0), 212 + (229 - 212) * ((t - 0.5) * 2.0))

    # Subtle radial highlight top-left
    dist_tl = np.sqrt((nx - 0.25) ** 2 + (ny - 0.20) ** 2)
    glow = np.exp(-((dist_tl / 0.45) ** 2)) * 42.0
    r = np.clip(r + glow, 0, 255).astype(np.uint8)
    g = np.clip(g + glow, 0, 255).astype(np.uint8)
    b = np.clip(b + glow * 0.6, 0, 255).astype(np.uint8)
    grad = Image.fromarray(np.dstack([r, g, b, np.full((s, s), 255, dtype=np.uint8)]), mode="RGBA")

    pad = int(s * padding_ratio)
    radius = int(s * 0.22)
    mask = Image.new("L", (s, s), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle([pad, pad, s - pad - 1, s - pad - 1], radius=radius, fill=255)
    img.paste(grad, (0, 0), mask)

    draw = ImageDraw.Draw(img)
    border_pad = pad + int(s * 0.015)
    draw.rounded_rectangle(
        [border_pad, border_pad, s - border_pad - 1, s - border_pad - 1],
        radius=max(1, radius - int(s * 0.015)),
        outline=(255, 255, 255, 65),
        width=max(2, int(s * 0.012)),
    )

    # Stylized N ribbon
    left_x = int(s * 0.27)
    right_x = int(s * 0.73)
    top_y = int(s * 0.26)
    bot_y = int(s * 0.74)
    bar_w = max(4, int(s * 0.115))

    # Left pillar
    draw.rounded_rectangle(
        [left_x, top_y, left_x + bar_w, bot_y],
        radius=bar_w // 2,
        fill=(255, 255, 255, 245),
    )
    # Right pillar
    draw.rounded_rectangle(
        [right_x - bar_w, top_y, right_x, bot_y],
        radius=bar_w // 2,
        fill=(224, 242, 254, 245),
    )
    # Diagonal bar connecting top-left to bottom-right
    p1 = (left_x + bar_w * 0.5, top_y + bar_w * 0.5)
    p2 = (right_x - bar_w * 0.5, bot_y - bar_w * 0.5)
    draw.line([p1, p2], fill=(255, 255, 255, 250), width=bar_w)
    # Soft accent dot
    dot_r = int(s * 0.055)
    cx, cy = right_x - bar_w // 2, top_y + bar_w // 2
    draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=(125, 211, 252, 255))

    return img.resize((size, size), Image.Resampling.LANCZOS)


def draw_start_png(size: int) -> Image.Image:
    """Render 4-pane Fluent N3xOS Start button icon."""
    ss = 4
    s = size * ss
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = int(s * 0.08)
    gap = int(s * 0.06)
    pane = (s - 2 * pad - gap) // 2
    rad = int(pane * 0.25)

    colors = [
        (56, 189, 248, 255),
        (14, 165, 233, 245),
        (2, 132, 199, 245),
        (79, 70, 229, 255),
    ]
    coords = [
        (pad, pad),
        (pad + pane + gap, pad),
        (pad, pad + pane + gap),
        (pad + pane + gap, pad + pane + gap),
    ]
    for (x, y), col in zip(coords, colors):
        draw.rounded_rectangle([x, y, x + pane, y + pane], radius=rad, fill=col)

    sw = max(3, int(s * 0.085))
    pts = [
        (int(s * 0.30), int(s * 0.69)),
        (int(s * 0.30), int(s * 0.31)),
        (int(s * 0.70), int(s * 0.69)),
        (int(s * 0.70), int(s * 0.31)),
    ]
    draw.line(pts, fill=(255, 255, 255, 248), width=sw, joint="curve")
    for px, py in pts:
        r = sw // 2
        draw.ellipse([px - r, py - r, px + r, py + r], fill=(255, 255, 255, 248))

    return img.resize((size, size), Image.Resampling.LANCZOS)


def make_horizon_wallpaper(width: int, height: int, dark: bool) -> Image.Image:
    """Generate a smooth Windows-11-inspired luminous Horizon bloom wallpaper."""
    # Compute at half resolution for speed and smooth upscale
    w, h = width // 2, height // 2
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = xx / w
    ny = yy / h

    if dark:
        base_r = 9 + 12 * (1.0 - ny) + 8 * nx
        base_g = 15 + 18 * (1.0 - ny) + 12 * nx
        base_b = 30 + 36 * (1.0 - ny) + 22 * (1.0 - nx)
    else:
        base_r = 224 + 22 * (1.0 - ny) - 10 * nx
        base_g = 238 + 14 * (1.0 - ny) - 4 * nx
        base_b = 251 + 4 * (1.0 - ny)

    # Organic luminous bloom center + ribbons
    cx, cy = 0.52, 0.48
    dx = (nx - cx) * 1.45
    dy = ny - cy
    dist = np.sqrt(dx * dx + dy * dy)
    angle = np.arctan2(dy, dx)

    wave1 = np.exp(-((dist - (0.30 + 0.07 * np.sin(angle * 3.0 + 0.6))) / 0.14) ** 2)
    wave2 = np.exp(-((dist - (0.20 + 0.06 * np.cos(angle * 2.0 - 0.8))) / 0.12) ** 2)
    core = np.exp(-((dist / 0.18) ** 2))
    arc = np.exp(-(((ny - (0.64 - 0.16 * np.sin(nx * math.pi))) / 0.18) ** 2))

    if dark:
        r = base_r + 14 * wave1 + 52 * wave2 + 40 * core + 10 * arc
        g = base_g + 110 * wave1 + 155 * wave2 + 125 * core + 55 * arc
        b = base_b + 200 * wave1 + 215 * wave2 + 195 * core + 120 * arc
    else:
        # Crisp bright blue/indigo ribbons over airy glass sky
        r = base_r - 115 * wave1 - 65 * wave2 - 140 * core - 35 * arc
        g = base_g - 42 * wave1 - 12 * wave2 - 48 * core - 12 * arc
        b = base_b + 4 * wave1 + 4 * wave2 + 4 * core + 3 * arc

    # Subtle top-right & bottom-left ambient aura
    aura = np.exp(-(((nx - 0.82) ** 2 + (ny - 0.18) ** 2) / 0.12))
    if dark:
        r += 25 * aura
        g += 55 * aura
        b += 110 * aura
    else:
        r -= 16 * aura
        g -= 5 * aura

    rgb = np.dstack([
        np.clip(r, 0, 255).astype(np.uint8),
        np.clip(g, 0, 255).astype(np.uint8),
        np.clip(b, 0, 255).astype(np.uint8),
    ])
    img = Image.fromarray(rgb, mode="RGB").resize((width, height), Image.Resampling.BICUBIC)
    return img.filter(ImageFilter.GaussianBlur(radius=1.2))


def make_spinner_frames(count: int = 36, size: int = 48) -> None:
    ss = 4
    s = size * ss
    pad = int(s * 0.14)
    stroke = max(4, int(s * 0.10))
    for idx in range(count):
        img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        # Subtle track ring
        draw.arc([pad, pad, s - pad, s - pad], start=0, end=360, fill=(255, 255, 255, 36), width=stroke)
        start_deg = (idx * (360 / count)) - 90
        sweep_deg = 95 + 35 * math.sin(idx * 2 * math.pi / count)
        draw.arc(
            [pad, pad, s - pad, s - pad],
            start=start_deg,
            end=start_deg + sweep_deg,
            fill=(56, 189, 248, 255),
            width=stroke,
        )
        frame = img.resize((size, size), Image.Resampling.LANCZOS)
        save_if_changed(frame, OUT / f"spinner-{idx:02d}.png")


def make_calamares_welcome(logo: Image.Image) -> Image.Image:
    w, h = 520, 320
    bg = make_horizon_wallpaper(w * 2, h * 2, dark=True).resize((w, h), Image.Resampling.LANCZOS).convert("RGBA")
    overlay = Image.new("RGBA", (w, h), (10, 18, 34, 90))
    bg = Image.alpha_composite(bg, overlay)
    logo_sm = logo.resize((128, 128), Image.Resampling.LANCZOS)
    bg.paste(logo_sm, ((w - 128) // 2, (h - 128) // 2), logo_sm)
    return bg.convert("RGB")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    write_text_if_changed(OUT / "n3xos-logo.svg", LOGO_SVG)
    write_text_if_changed(OUT / "n3xos-start.svg", START_SVG)

    logo256 = draw_logo_png(256)
    save_if_changed(logo256, OUT / "n3xos-logo-256.png")
    save_if_changed(logo256.resize((128, 128), Image.Resampling.LANCZOS), OUT / "n3xos-logo-128.png")
    save_if_changed(logo256.resize((64, 64), Image.Resampling.LANCZOS), OUT / "n3xos-logo-64.png")
    save_if_changed(logo256.resize((160, 160), Image.Resampling.LANCZOS), OUT / "plymouth-logo.png")
    save_if_changed(logo256.resize((128, 128), Image.Resampling.LANCZOS), OUT / "calamares-logo.png")
    save_if_changed(logo256.resize((64, 64), Image.Resampling.LANCZOS), OUT / "calamares-icon.png")

    start64 = draw_start_png(64)
    save_if_changed(start64, OUT / "n3xos-start-64.png")

    light_wp = make_horizon_wallpaper(1920, 1080, dark=False)
    save_if_changed(light_wp, OUT / "wallpaper-horizon-light.png", optimize=True)

    dark_wp = make_horizon_wallpaper(1920, 1080, dark=True)
    save_if_changed(dark_wp, OUT / "wallpaper-horizon-dark.png", optimize=True)

    make_spinner_frames(36, 48)
    save_if_changed(make_calamares_welcome(logo256), OUT / "calamares-welcome.png", optimize=True)

    print(f"Generated N3xOS Horizon assets in {OUT}")


if __name__ == "__main__":
    main()
