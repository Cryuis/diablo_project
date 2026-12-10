"""
tools/make_house_sprite.py
Turn the source cottage render (assets/village_obj/proper house.jfif) into a
game-ready sprite: flood-fill the black backdrop away from the edges, seal the
thin shadow gaps that belong to the building, trim the empty border, and save
assets/village_obj/proper_house.png as RGBA.
"""

from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = PROJECT_ROOT / "assets" / "village_obj" / "proper house.jfif"
OUTPUT_PATH = PROJECT_ROOT / "assets" / "village_obj" / "proper_house.png"

# The render sits on a flat near-black backdrop. Only near-black pixels that
# are connected to the image border count as backdrop.
BACKGROUND_MAX_CHANNEL = 24
# The cottage is very dark, so its shaded gaps blend into the backdrop. A
# closing this wide treats the building as one solid silhouette and keeps those
# gaps as opaque shadow instead of punching holes through the walls.
SILHOUETTE_SEAL_RADIUS = 40


def background_mask(rgb):
    """True where a near-black pixel is connected to the image border."""
    near_black = rgb.max(axis=2) <= BACKGROUND_MAX_CHANNEL
    labels, _ = ndimage.label(near_black)
    border_labels = np.unique(
        np.concatenate(
            (labels[0], labels[-1], labels[:, 0], labels[:, -1])
        )
    )
    border_labels = border_labels[border_labels != 0]
    return np.isin(labels, border_labels)


def silhouette_mask(background):
    """Solid building shape with interior backdrop pockets sealed."""
    radius = SILHOUETTE_SEAL_RADIUS
    offsets = np.ogrid[-radius : radius + 1, -radius : radius + 1]
    disk = offsets[0] ** 2 + offsets[1] ** 2 <= radius**2
    solid = ndimage.binary_closing(~background, structure=disk)
    return ndimage.binary_fill_holes(solid)


def main():
    image = Image.open(SOURCE_PATH).convert("RGB")
    rgb = np.asarray(image).astype(np.int16)
    solid = silhouette_mask(background_mask(rgb))
    alpha = np.where(solid, 255, 0).astype(np.uint8)

    rgba = np.dstack((np.asarray(image), alpha))
    sprite = Image.fromarray(rgba, mode="RGBA")

    bounds = sprite.getbbox()
    if bounds is None:
        raise ValueError("The source render has no opaque pixels.")
    sprite = sprite.crop(bounds)

    sprite.save(OUTPUT_PATH)
    print(
        f"Wrote {OUTPUT_PATH.relative_to(PROJECT_ROOT)} "
        f"({sprite.width}x{sprite.height})"
    )


if __name__ == "__main__":
    main()
