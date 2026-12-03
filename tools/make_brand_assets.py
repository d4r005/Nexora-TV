#!/usr/bin/env python3
"""Genera los recursos de marca de Nexora TV a partir del logo original.

Uso:
    python3 tools/make_brand_assets.py ruta/al/logo.png

Escribe en app/src/main/res (iconos, banner de TV, logo, arranque) y en store/
(icono 512, banner 1280x720 y feature graphic). Requiere Pillow y numpy.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RES = "app/src/main/res"
BG = (3, 3, 28)          # fondo de la app (#03031C)
GLOW = (48, 9, 128)      # resplandor violeta detras de la marca
MARK_BOX = (166, 74, 880, 392)     # N + anillo
FULL_BOX = (0, 74, 1024, 683)      # logo completo (marca + nombre + arco)


def key_out(img, lo=13.0, hi=42.0):
    """Convierte el fondo casi negro del logo en transparencia suave."""
    a = np.array(img.convert("RGB")).astype(np.float32)
    alpha = np.clip((a.max(axis=2) - lo) / (hi - lo), 0, 1)
    return Image.fromarray(np.dstack([a, alpha * 255]).astype(np.uint8), "RGBA")


def glow_bg(size, inner=GLOW, outer=BG, radius=0.60, strength=0.9):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2
    d = np.sqrt((x - c) ** 2 + (y - c) ** 2) / (size * radius)
    t = np.clip(d, 0, 1) ** 1.9 * strength
    arr = np.zeros((size, size, 3), np.float32)
    for i in range(3):
        arr[..., i] = inner[i] * (1 - t) + outer[i] * t
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")


def scale_w(img, w):
    r = w / img.width
    return img.resize((max(1, round(img.width * r)), max(1, round(img.height * r))), Image.LANCZOS)


def shadow(img, blur=22, alpha=150):
    img = img.convert("RGBA")
    pad = blur * 2
    canvas = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    canvas.alpha_composite(img, (pad, pad))
    sh = canvas.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha / 255))
    out = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    out.paste(Image.new("RGBA", canvas.size, (0, 0, 0, 255)), (0, 0), sh)
    out.alpha_composite(canvas)
    return out


def center(base, img, cy=None):
    x = (base.width - img.width) // 2
    y = (base.height - img.height) // 2 if cy is None else cy - img.height // 2
    base.alpha_composite(img, (x, y))
    return base


def banner(w, h, logo):
    base = glow_bg(max(w, h), radius=0.75).resize((w, h), Image.LANCZOS).convert("RGBA")
    art = scale_w(key_out(logo), int(w * 0.82))
    if art.height > h * 0.88:
        art = art.resize((round(art.width * (h * 0.88) / art.height), int(h * 0.88)), Image.LANCZOS)
    return center(base, shadow(art, 26, 150)).convert("RGB")


def main(src_path):
    src = Image.open(src_path).convert("RGB")
    full = src.crop(FULL_BOX)
    mark = src.crop(MARK_BOX)

    os.makedirs(f"{RES}/drawable-nodpi", exist_ok=True)
    full.save(f"{RES}/drawable-nodpi/logo_nexora.png", optimize=True)
    mark.save(f"{RES}/drawable-nodpi/logo_mark.png", optimize=True)

    # icono de launcher: marca sobre resplandor de marca
    size = 512
    icon = center(
        glow_bg(size).convert("RGBA"),
        shadow(scale_w(key_out(mark), int(size * 0.78)), 24, 170),
        cy=int(size * 0.50),
    ).convert("RGB")

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    round_icon = icon.convert("RGBA")
    round_icon.putalpha(mask)

    for dpi, px in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
        folder = f"{RES}/mipmap-{dpi}"
        os.makedirs(folder, exist_ok=True)
        icon.resize((px, px), Image.LANCZOS).save(f"{folder}/ic_launcher.png", optimize=True)
        round_icon.resize((px, px), Image.LANCZOS).save(f"{folder}/ic_launcher_round.png", optimize=True)

    # capa frontal del icono adaptativo (108dp, marca dentro de la zona segura)
    a = 432
    fg = Image.new("RGBA", (a, a), (0, 0, 0, 0))
    center(fg, shadow(scale_w(key_out(mark), int(a * 0.68)), 18, 170), cy=a // 2)
    fg.save(f"{RES}/drawable-nodpi/ic_launcher_foreground.png", optimize=True)

    # banner de Android TV y piezas de Play Store
    banner(640, 360, full).save(f"{RES}/drawable-nodpi/tv_banner.png", optimize=True)
    os.makedirs("store", exist_ok=True)
    icon.save("store/icon_512.png", optimize=True)
    banner(1280, 720, full).save("store/tv_banner_1280x720.png", optimize=True)
    banner(1024, 500, full).save("store/feature_graphic_1024x500.png", optimize=True)
    print("Recursos de marca generados.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "logo.png")
