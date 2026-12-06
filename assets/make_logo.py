"""Génère le logo original FuraxTahoe (PNG, plusieurs tailles).

Design 100% original : pas de reprise des logos/icônes Apple.
Esprit "verre liquide" (dégradé bleu -> violet -> doré, flou
translucide) + silhouette de disque dur stylisée en traits simples,
pas une icône système réelle.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = Path(__file__).parent
SIZE = 1024


def _lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_background(size: int) -> Image.Image:
    """Dégradé diagonal bleu nuit -> violet -> doré, façon verre liquide."""
    img = Image.new("RGB", (size, size))
    px = img.load()

    c1 = (20, 30, 70)     # bleu nuit
    c2 = (110, 70, 180)   # violet
    c3 = (210, 160, 90)   # doré chaud

    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * size)
            if t < 0.5:
                color = _lerp(c1, c2, t / 0.5)
            else:
                color = _lerp(c2, c3, (t - 0.5) / 0.5)
            px[x, y] = color

    return img


def make_glass_disc(size: int) -> Image.Image:
    """Silhouette de disque original : anneau + point central, style minimal."""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    cx, cy = size // 2, size // 2
    outer_r = int(size * 0.34)
    ring_w = int(size * 0.07)
    inner_hole_r = int(size * 0.07)

    # Anneau extérieur (contour du "disque"), blanc translucide
    draw.ellipse(
        [cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r],
        outline=(255, 255, 255, 235),
        width=ring_w,
    )

    # Petit disque central plein (moyeu), blanc quasi opaque
    draw.ellipse(
        [cx - inner_hole_r, cy - inner_hole_r, cx + inner_hole_r, cy + inner_hole_r],
        fill=(255, 255, 255, 230),
    )

    # Trois encoches fines autour de l'anneau, pour évoquer un plateau
    # sans dessiner une icône système réelle.
    notch_len = int(size * 0.09)
    for angle_deg in (40, 160, 280):
        angle = math.radians(angle_deg)
        x1 = cx + math.cos(angle) * (outer_r - ring_w // 2)
        y1 = cy + math.sin(angle) * (outer_r - ring_w // 2)
        x2 = cx + math.cos(angle) * (outer_r - ring_w // 2 + notch_len)
        y2 = cy + math.sin(angle) * (outer_r - ring_w // 2 + notch_len)
        draw.line([(x1, y1), (x2, y2)], fill=(255, 255, 255, 180), width=int(size * 0.018))

    return layer


def make_rounded_mask(size: int, radius_ratio: float = 0.22) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    radius = int(size * radius_ratio)
    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return mask


def build_logo(size: int = SIZE) -> Image.Image:
    bg = make_background(size).convert("RGBA")

    # Flou léger pour un effet "verre" sur le fond.
    bg = bg.filter(ImageFilter.GaussianBlur(radius=size * 0.01))

    # Voile blanc semi-transparent pour l'effet glassmorphism.
    veil = Image.new("RGBA", (size, size), (255, 255, 255, 40))
    bg = Image.alpha_composite(bg, veil)

    disc = make_glass_disc(size)
    composed = Image.alpha_composite(bg, disc)

    mask = make_rounded_mask(size)
    composed.putalpha(mask)

    return composed


def main() -> None:
    logo = build_logo(SIZE)
    logo.save(OUT_DIR / "logo_1024.png")

    for s in (512, 256, 128, 64, 32):
        logo.resize((s, s), Image.LANCZOS).save(OUT_DIR / f"logo_{s}.png")

    print(f"Logo généré dans {OUT_DIR}")


if __name__ == "__main__":
    main()
