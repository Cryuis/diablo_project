"""Prepare the two alternate village-house renders as transparent sprites."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = PROJECT_ROOT / "assets" / "village_obj"


def save_sprite(rgb, alpha, output_path):
    """Bleed edge colors into transparent pixels to prevent pink halos."""
    transparent = alpha == 0
    if transparent.any():
        nearest = ndimage.distance_transform_edt(
            transparent, return_distances=False, return_indices=True
        )
        rgb = rgb.copy()
        rgb[transparent] = rgb[nearest[0][transparent], nearest[1][transparent]]
    sprite = Image.fromarray(np.dstack((rgb, alpha)), "RGBA")
    bounds = sprite.getchannel("A").getbbox()
    sprite.crop(bounds).save(output_path)


def magenta_background(rgb, pink_threshold):
    """Find solid and JPEG-fringed magenta pixels in the source art."""
    red, green, blue = rgb.transpose(2, 0, 1)
    magenta = (
        (red >= pink_threshold)
        & (blue >= pink_threshold - 25)
        & (green <= 90)
    ) | (
        (red >= 55)
        & (blue >= 45)
        & (red - green >= 24)
        & (blue - green >= 20)
        & (np.abs(red.astype(np.int16) - blue.astype(np.int16)) <= 45)
    )
    return magenta


def make_longhouse():
    image = Image.open(ASSET_DIR / "house2.jfif").convert("RGB")
    rgb = np.asarray(image).astype(np.uint8)
    background = magenta_background(rgb, 190)
    # Seal dark gaps between the roof and walls so the building remains solid.
    radius = 18
    y, x = np.ogrid[-radius : radius + 1, -radius : radius + 1]
    disk = x * x + y * y <= radius * radius
    silhouette = ndimage.binary_closing(~background, structure=disk)
    silhouette = ndimage.binary_fill_holes(silhouette)
    silhouette &= ~background
    alpha = np.where(silhouette, 255, 0).astype(np.uint8)
    save_sprite(rgb, alpha, ASSET_DIR / "town_longhouse.png")


def make_cabin():
    image = Image.open(ASSET_DIR / "house.png").convert("RGB")
    rgb = np.asarray(image).astype(np.uint8)
    mask = Image.new("L", image.size, 0)
    # Trace the cabin itself, excluding the large black oval baked into the
    # source render. Magenta edge pixels inside this shape are also discarded.
    ImageDraw.Draw(mask).polygon(
        [
            (15, 122), (48, 73), (132, 1), (188, 108), (188, 201),
            (178, 207), (166, 211), (158, 217), (150, 219),
            (144, 215), (138, 216), (126, 211), (109, 212),
            (88, 211), (71, 210), (50, 211), (15, 209),
        ],
        fill=255,
    )
    magenta_pixels = magenta_background(rgb, 190)
    alpha = np.asarray(mask).copy()
    alpha[magenta_pixels] = 0
    y, x = np.ogrid[: image.height, : image.width]
    black_ground_shadow = (
        (rgb.max(axis=2) <= 35)
        & (y > 185)
        & ((x < 105) | (x > 160))
    )
    alpha[black_ground_shadow] = 0
    save_sprite(rgb, alpha, ASSET_DIR / "town_cabin.png")


if __name__ == "__main__":
    make_longhouse()
    make_cabin()
    print("Prepared town_longhouse.png and town_cabin.png")
