"""
tools/clean_sprites.py
Clean outdoor_extra.png: remove magenta/white backgrounds, decontaminate edges,
extract sprites via 8-connected component labeling, save to sprites.json.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = PROJECT_ROOT / "assets" / "tiles" / "outdoor_extra.png"
OUTPUT_PNG = PROJECT_ROOT / "assets" / "tiles" / "outdoor_extra_clean.png"
OUTPUT_JSON = PROJECT_ROOT / "sprites.json"

MAGENTA = np.array([255, 0, 255], dtype=np.int16)
WHITE = np.array([255, 255, 255], dtype=np.int16)

COLOR_TOLERANCE = 40          # tolerance for JPEG/noise around magenta & white
MIN_SPRITE_PIXELS = 1000      # filter tiny JPEG dust artifacts
EDGE_DECONTAM_PX = 3          # edge decontamination width in pixels


def is_background(rgb: np.ndarray) -> np.ndarray:
    """Return boolean mask where True = magenta or white (within tolerance)."""
    mag_mask = np.all(np.abs(rgb - MAGENTA) <= COLOR_TOLERANCE, axis=2)
    white_mask = np.all(np.abs(rgb - WHITE) <= COLOR_TOLERANCE, axis=2)
    return mag_mask | white_mask


def clean_image(path: Path) -> Image.Image:
    """Load PNG, strip magenta/white background, decontaminate edges, return RGBA Image."""
    img = Image.open(path).convert("RGBA")
    arr = np.array(img).astype(np.int16)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3].copy()

    bg_mask = is_background(rgb)
    alpha[bg_mask] = 0  # kill background alpha

    # --- Edge decontamination ------------------------------------------------
    # Dilate background to find the fringe, then kill foreground pixels there
    # that are still contaminated (magenta/white bleed).
    bg_dilated = ndimage.binary_dilation(bg_mask, iterations=EDGE_DECONTAM_PX)
    edge_fringe = bg_dilated & ~bg_mask & (alpha > 0)
    contaminated_fringe = edge_fringe & is_background(rgb)
    alpha[contaminated_fringe] = 0

    # Optional: replace RGB of remaining edge pixels with a bleed-free neighbor
    valid_fg = (alpha > 0) & ~is_background(rgb)
    for _ in range(EDGE_DECONTAM_PX):
        contaminated = (alpha > 0) & is_background(rgb)
        if not contaminated.any():
            break
        donor_mask = ndimage.binary_dilation(valid_fg, iterations=1)
        need_replacement = contaminated & donor_mask
        if not need_replacement.any():
            break
        ys, xs = np.where(need_replacement)
        for y, x in zip(ys, xs):
            y0, y1 = max(0, y - 2), min(rgb.shape[0], y + 3)
            x0, x1 = max(0, x - 2), min(rgb.shape[1], x + 3)
            neigh = rgb[y0:y1, x0:x1].reshape(-1, 3)
            neigh_alpha = alpha[y0:y1, x0:x1].reshape(-1)
            valid = neigh[neigh_alpha > 0]
            if len(valid) > 0:
                rgb[y, x] = valid.mean(axis=0)
        valid_fg = (alpha > 0) & ~is_background(rgb)

    # Build output as uint8 (PIL RGBA needs uint8)
    out = np.zeros(arr.shape, dtype=np.uint8)
    out[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def extract_sprites(clean_img: Image.Image, min_pixels: int = MIN_SPRITE_PIXELS):
    """8-connected component labeling; return list of sprite dicts with bboxes."""
    arr = np.array(clean_img)
    alpha = arr[:, :, 3]
    binary = alpha > 0

    structure = np.ones((3, 3), dtype=int)  # 8-connectivity
    labeled, num_features = ndimage.label(binary, structure=structure)

    sprites = []
    for i in range(1, num_features + 1):
        comp = labeled == i
        count = int(comp.sum())
        if count < min_pixels:
            continue

        rows = np.any(comp, axis=1)
        cols = np.any(comp, axis=0)
        r_idx = np.where(rows)[0]
        c_idx = np.where(cols)[0]
        rmin, rmax = int(r_idx[0]), int(r_idx[-1])
        cmin, cmax = int(c_idx[0]), int(c_idx[-1])

        sprites.append({
            "id": i,
            "x": cmin,
            "y": rmin,
            "w": cmax - cmin + 1,
            "h": rmax - rmin + 1,
            "pixel_count": count,
        })

    # Sort top-to-bottom, left-to-right for stable IDs
    sprites.sort(key=lambda s: (s["y"], s["x"]))
    for idx, s in enumerate(sprites, start=1):
        s["atlas_id"] = idx
    return sprites


def main():
    if not INPUT_PATH.exists():
        print(f"ERROR: {INPUT_PATH} not found.", file=sys.stderr)
        sys.exit(1)

    print(f"Loading {INPUT_PATH} ...")
    clean = clean_image(INPUT_PATH)
    clean.save(OUTPUT_PNG)
    print(f"Saved cleaned PNG: {OUTPUT_PNG} ({clean.size})")

    print("Extracting sprites (8-connected components) ...")
    sprites = extract_sprites(clean)
    print(f"Found {len(sprites)} sprites (min {MIN_SPRITE_PIXELS} px).")

    atlas = {
        "source": str(INPUT_PATH),
        "clean_png": str(OUTPUT_PNG),
        "size": list(clean.size),
        "magenta_color_key": [255, 0, 255],
        "white_color_key": [255, 255, 255],
        "color_tolerance": COLOR_TOLERANCE,
        "sprites": sprites,
    }
    with open(OUTPUT_JSON, "w") as f:
        json.dump(atlas, f, indent=2)
    print(f"Saved atlas: {OUTPUT_JSON}")

    # Print summary of largest sprites (likely architecture)
    print("\nLargest sprites (candidate architecture):")
    for s in sorted(sprites, key=lambda x: -x["pixel_count"])[:20]:
        print(f"  id={s['atlas_id']:3d} x={s['x']:5d} y={s['y']:5d} "
              f"w={s['w']:4d} h={s['h']:4d} px={s['pixel_count']:6d}")


if __name__ == "__main__":
    main()