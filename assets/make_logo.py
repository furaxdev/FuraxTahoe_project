"""Processes the flat-design logo provided by the user (Gemini).

The source logo is extracted from an export sheet (JPEG, the
transparency checkerboard rendered as opaque grey/white pixels).
This script:
1. Masks the image with a precise circle, removing the checkerboard,
   the export sheet's frame, and any border residue in one step.
2. Exports all sizes (1024, 512, 256, 128, 64, 32).

Original design provided by the user, not an Apple asset.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ASSETS_DIR = Path(__file__).parent
RAW_SOURCE = Path("/tmp/logo_extracted_raw2.png")


def apply_circle_mask(img: Image.Image, inset_px: float = 1.5) -> Image.Image:
    """Forces a perfect circular mask onto the square source image,
    which removes the checkerboard, the sheet's frame, and any edge
    residue at once, without relying on color detection.
    `inset_px` slightly shrinks the radius to cut off the residual
    anti-aliased edge fringe.
    """
    img = img.convert("RGBA")
    w, h = img.size
    side = min(w, h)

    # Crop to a square centered on the content first.
    left = (w - side) // 2
    top = (h - side) // 2
    img = img.crop((left, top, left + side, top + side))

    # Supersampled mask (4x) for a smooth edge, then downscale.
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
        raise SystemExit(f"Source not found: {RAW_SOURCE}")

    img = Image.open(RAW_SOURCE)
    img = apply_circle_mask(img)

    # High-resolution reference master.
    master = img.resize((1024, 1024), Image.LANCZOS)
    master.save(ASSETS_DIR / "logo_1024.png")

    for s in (512, 256, 128, 64, 32):
        master.resize((s, s), Image.LANCZOS).save(ASSETS_DIR / f"logo_{s}.png")

    print(f"Logo regenerated in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
