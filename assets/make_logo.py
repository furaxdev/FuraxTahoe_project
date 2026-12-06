"""Traite le logo flat-design fourni par l'utilisateur (Gemini).

Le logo source est extrait d'une planche d'export (JPEG, damier de
transparence rendu en pixels gris/blancs opaques). Ce script :
1. Détecte le damier de transparence (pixels neutres gris/blancs,
   faible saturation) et le rend réellement transparent.
2. Recadre sur le cercle du logo.
3. Exporte toutes les tailles (1024, 512, 256, 128, 64, 32).

Design original fourni par l'utilisateur, pas un asset Apple.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

ASSETS_DIR = Path(__file__).parent
RAW_SOURCE = Path("/tmp/logo_extracted_raw2.png")


def apply_circle_mask(img: Image.Image, inset_px: float = 1.5) -> Image.Image:
    """Force un masque circulaire parfait sur l'image carrée source,
    ce qui élimine d'un coup le damier, le cadre de la planche et
    tout résidu de bordure, sans dépendre de la détection de couleur.
    `inset_px` grignote légèrement le rayon pour couper le liseré
    anti-aliasé résiduel du bord.
    """
    img = img.convert("RGBA")
    w, h = img.size
    side = min(w, h)

    # Recadre d'abord en carré centré sur le contenu.
    left = (w - side) // 2
    top = (h - side) // 2
    img = img.crop((left, top, left + side, top + side))

    # Mask supersamplé (4x) pour un contour lisse, puis downscale.
    scale = 4
    big = side * scale
    mask_big = Image.new("L", (big, big), 0)
    draw = ImageDraw.Draw(mask_big)
    r = big / 2 - inset_px * scale
    cx = cy = big / 2
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    mask = mask_big.resize((side, side), Image.LANCZOS)

    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    out.paste(img, (0, 0))
    out.putalpha(mask)
    return out


def main() -> None:
    if not RAW_SOURCE.exists():
        raise SystemExit(f"Source introuvable : {RAW_SOURCE}")

    img = Image.open(RAW_SOURCE)
    img = apply_circle_mask(img)

    # Haute résolution de référence.
    master = img.resize((1024, 1024), Image.LANCZOS)
    master.save(ASSETS_DIR / "logo_1024.png")

    for s in (512, 256, 128, 64, 32):
        master.resize((s, s), Image.LANCZOS).save(ASSETS_DIR / f"logo_{s}.png")

    print(f"Logo régénéré dans {ASSETS_DIR}")


if __name__ == "__main__":
    main()
