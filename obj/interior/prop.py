"""Shared sprite loading for the room furnishings.

The furniture art lives on one concept sheet,
assets/village_obj/interrior.png, laid out as separate sprites on a
transparent background. Each furnishing module names its sprite here and picks
the height it should be drawn at; the width follows the sprite's aspect ratio.
"""

from pathlib import Path

import pygame


SHEET_ASSET = "assets/village_obj/interrior.png"
SHEET_PATH = Path(__file__).resolve().parents[2] / SHEET_ASSET

# Tight sprite bounds inside the sheet.
SPRITE_RECTS = {
    "barrel": (706, 980, 87, 122),
    "bed": (447, 685, 194, 163),
    "chest": (698, 724, 119, 117),
    "firewood": (273, 748, 111, 82),
    "hearth": (43, 647, 168, 216),
    "pots": (481, 998, 112, 102),
    "stool": (299, 1005, 76, 96),
    "table": (37, 965, 193, 159),
}

_sheet = None
_images = {}


def _load_sheet():
    global _sheet
    if _sheet is None:
        sheet = pygame.image.load(str(SHEET_PATH))
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert_alpha()
        _sheet = sheet
    return _sheet


def furnishing_image(sprite, height):
    """Return this sprite scaled to the requested height, cached."""
    key = (sprite, height)
    image = _images.get(key)
    if image is not None:
        return image

    source = _load_sheet().subsurface(pygame.Rect(SPRITE_RECTS[sprite])).copy()
    source_width, source_height = source.get_size()
    size = (
        max(1, round(source_width * height / source_height)),
        max(1, height),
    )
    image = pygame.transform.smoothscale(source, size)
    _images[key] = image
    return image


class InteriorProp:
    """One furnishing sprite standing on the floor.

    Subclasses set the sprite, the drawn height, the ground footprint it covers
    and whether that footprint blocks the player.
    """

    sprite = None
    height = 60
    footprint = (1, 1)
    blocks = True
    draw_offset = (0, 0)

    def __init__(self):
        self.image = furnishing_image(self.sprite, self.height)

    def draw(self, surface, ground_position):
        surface.blit(
            self.image,
            self.image.get_rect(midbottom=ground_position),
        )
