"""The village cottage sprite used by the game and the world editor.

The art is a transparent cut-out produced by tools/make_house_sprite.py from
the source render (assets/village_obj/proper house.jfif). The cottage walls
cover a 5 x 5 block of ground tiles and the sprite is drawn so its base sits on
the front corner of that footprint, which is also what the player collides with.
"""

from pathlib import Path

import pygame

from obj.fence.fence import make_preview_surface


HOUSE_ASSET = "assets/village_obj/proper_house.png"
HOUSE_IMAGE_PATH = Path(__file__).resolve().parents[2] / HOUSE_ASSET

# The rendered walls are slightly wider than 2 x n tiles, so a 5 x 5 block
# covers the whole drawn base instead of leaving walkable strips at its edges.
HOUSE_FOOTPRINT = (5, 5)
# The sprite's front-left wall base overhangs the block by one tile row. These
# offsets from the anchor stay blocked so the player cannot walk into it.
HOUSE_OVERHANG_OFFSETS = ((1, 5), (2, 5), (3, 5))
# Entry trigger sits directly outside the painted door on the front-right wall,
# not inside the wall footprint or off to the side of the door.
HOUSE_DOOR_OFFSET = (5, 3)
# One tile further out on the doorstep path so leaving does not re-enter.
HOUSE_DOOR_EXIT_OFFSET = (6, 3)
# Mirrors world_data.TILE_HEIGHT // 2 without importing it back (circular).
HOUSE_HALF_TILE_WIDTH = 25
HOUSE_HALF_TILE_HEIGHT = 12

HOUSE_RENDER_SIZE = (224, 163)
HOUSE_PREVIEW_SIZE = (64, 47)

HOUSE_VARIANTS = {
    "house": {
        "label": "House",
        "render_size": HOUSE_RENDER_SIZE,
        "preview_size": HOUSE_PREVIEW_SIZE,
    },
}


def load_sheet(image_path):
    sheet = pygame.image.load(str(image_path))
    if pygame.display.get_surface() is not None:
        return sheet.convert_alpha()
    return sheet


def footprint_tiles(grid_x, grid_y, footprint=HOUSE_FOOTPRINT):
    """Return the ground tiles covered by an object at this anchor."""
    width, height = footprint
    return [
        (grid_x + offset_x, grid_y + offset_y)
        for offset_y in range(height)
        for offset_x in range(width)
    ]


def collision_tiles(grid_x, grid_y):
    """Tiles the cottage blocks, including its overhanging front-left base."""
    tiles = footprint_tiles(grid_x, grid_y)
    tiles.extend(
        (grid_x + offset_x, grid_y + offset_y)
        for offset_x, offset_y in HOUSE_OVERHANG_OFFSETS
    )
    return tiles


def house_door_tile(grid_x, grid_y):
    """The doorway tile in front of the cottage's door."""
    offset_x, offset_y = HOUSE_DOOR_OFFSET
    return grid_x + offset_x, grid_y + offset_y


def house_door_exit_tile(grid_x, grid_y):
    """The tile outside the cottage door where the player steps back out."""
    offset_x, offset_y = HOUSE_DOOR_EXIT_OFFSET
    return grid_x + offset_x, grid_y + offset_y


class House:
    """Renders the cottage sprite."""

    def __init__(self, variant="house"):
        self.default_variant = variant
        self.images = {}
        self.preview_images = {}
        sheet = load_sheet(HOUSE_IMAGE_PATH)
        for name, spec in HOUSE_VARIANTS.items():
            scaled = pygame.transform.smoothscale(sheet, spec["render_size"])
            self.images[name] = scaled
            self.preview_images[name] = make_preview_surface(
                scaled,
                spec["preview_size"],
            )
        self.image = self.images[variant]
        self.preview_image = self.preview_images[variant]

    def ground_anchor(self, ground_position, variant=None):
        """Front corner of the footprint, where the walls meet the ground."""
        width, height = HOUSE_FOOTPRINT
        return (
            ground_position[0]
            + (width - height) * HOUSE_HALF_TILE_WIDTH,
            ground_position[1]
            + (width + height - 1) * HOUSE_HALF_TILE_HEIGHT,
        )

    def get_rect(self, ground_position, variant=None):
        name = variant or self.default_variant
        image = self.images[name]
        anchor_x, anchor_y = self.ground_anchor(ground_position)
        return image.get_rect(midbottom=(anchor_x, anchor_y))

    def draw(self, surface, ground_position, variant=None, alpha=255):
        name = variant or self.default_variant
        alpha = max(0, min(255, round(alpha)))
        if alpha <= 0:
            return
        image = self.images[name]
        if alpha < 255:
            image = image.copy()
            image.set_alpha(alpha)
        surface.blit(image, self.get_rect(ground_position, variant=name))
