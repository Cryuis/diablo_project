"""Exterior house variants used by the town and world editor."""

from pathlib import Path

import pygame

from obj.fence.fence import make_preview_surface


HOUSE_ASSET = "assets/village_obj/proper_house.png"
HOUSE_IMAGE_PATH = Path(__file__).resolve().parents[2] / HOUSE_ASSET

PLAYER_HOUSE_ASSET = "assets/village_obj/player_house.png"

KUBO_ASSET = "assets/village_obj/kubo.png"
LONGHOUSE_ASSET = "assets/village_obj/town_longerhouse.png"

# Town houses all use the same collision footprint; the longhouse is longer
# but shares the same height as a regular house.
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

# Render sizes keep the door tall enough for the player (~84 px) without
# making houses dominate the screen.  scale (nearest-neighbor) keeps
# pixel-art edges crisp instead of blurring/splitting.
HOUSE_RENDER_SIZE = (320, 240)
HOUSE_PREVIEW_SIZE = (96, 72)

# Longerhouse is longer than a regular house but same height.
LONGHOUSE_FOOTPRINT = (10, 5)
LONGHOUSE_RENDER_SIZE = (480, 200)
LONGHOUSE_PREVIEW_SIZE = (120, 52)

# Kubo is a bamboo hut on stilts - larger render for better visibility.
KUBO_FOOTPRINT = (5, 5)
KUBO_RENDER_SIZE = (320, 320)
KUBO_PREVIEW_SIZE = (80, 80)

HOUSE_VARIANTS = {
    "house": {
        "label": "House",
        "asset": HOUSE_ASSET,
        "render_size": HOUSE_RENDER_SIZE,
        "preview_size": HOUSE_PREVIEW_SIZE,
        "footprint": HOUSE_FOOTPRINT,
        "enterable": True,
    },
    "closed_house": {
        "label": "Closed Town House",
        "asset": HOUSE_ASSET,
        "render_size": HOUSE_RENDER_SIZE,
        "preview_size": HOUSE_PREVIEW_SIZE,
        "footprint": HOUSE_FOOTPRINT,
        "enterable": False,
    },
    "player_house": {
        "label": "Player House",
        "asset": PLAYER_HOUSE_ASSET,
        "render_size": (400, 300),
        "preview_size": (100, 75),
        "footprint": HOUSE_FOOTPRINT,
        "enterable": True,
    },
    "longhouse": {
        "label": "Town Longhouse",
        "asset": LONGHOUSE_ASSET,
        "render_size": LONGHOUSE_RENDER_SIZE,
        "preview_size": LONGHOUSE_PREVIEW_SIZE,
        "footprint": LONGHOUSE_FOOTPRINT,
        "enterable": True,
    },
    "closed_longhouse": {
        "label": "Closed Longhouse",
        "asset": LONGHOUSE_ASSET,
        "render_size": LONGHOUSE_RENDER_SIZE,
        "preview_size": LONGHOUSE_PREVIEW_SIZE,
        "footprint": LONGHOUSE_FOOTPRINT,
        "enterable": False,
    },
    "kubo": {
        "label": "Kubo",
        "asset": KUBO_ASSET,
        "render_size": KUBO_RENDER_SIZE,
        "preview_size": KUBO_PREVIEW_SIZE,
        "footprint": KUBO_FOOTPRINT,
        "enterable": True,
    },
    "closed_kubo": {
        "label": "Closed Kubo",
        "asset": KUBO_ASSET,
        "render_size": KUBO_RENDER_SIZE,
        "preview_size": KUBO_PREVIEW_SIZE,
        "footprint": KUBO_FOOTPRINT,
        "enterable": False,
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


def collision_tiles(grid_x, grid_y, variant="house"):
    """Tiles the house blocks; closed variants also block their doorway.

    A one-tile margin around the footprint keeps the player from walking
    right up to the walls.  Enterable houses leave the doorway tile open so
    the player can still step inside.
    """
    spec = HOUSE_VARIANTS.get(variant, {})
    footprint = spec.get("footprint", HOUSE_FOOTPRINT)
    width, height = footprint
    tiles = set(footprint_tiles(grid_x, grid_y, footprint))
    # Wall overhang at the front.
    overhang = tuple(
        (offset_x, height) for offset_x in range(1, min(5, width))
    )
    for ox, oy in overhang:
        tiles.add((grid_x + ox, grid_y + oy))
    # One-tile margin around the whole house so the player can't walk right
    # up to the walls.
    margin = 1
    for dy in range(-margin, height + margin):
        for dx in range(-margin, width + margin):
            tiles.add((grid_x + dx, grid_y + dy))
    door_tile = house_door_tile(grid_x, grid_y, variant)
    if spec.get("enterable", True):
        tiles.discard(door_tile)  # player can walk into the door
    else:
        tiles.add(door_tile)  # closed houses block the doorway
    return tiles


def house_door_tile(grid_x, grid_y, variant="house"):
    """The doorway tile in front of the cottage's door."""
    spec = HOUSE_VARIANTS.get(variant, {})
    footprint = spec.get("footprint", HOUSE_FOOTPRINT)
    width, height = footprint
    # Door sits at the front-right corner of the footprint.
    offset_x = width
    offset_y = height // 2
    return grid_x + offset_x, grid_y + offset_y


def house_door_exit_tile(grid_x, grid_y, variant="house"):
    """The tile outside the cottage door where the player steps back out."""
    spec = HOUSE_VARIANTS.get(variant, {})
    footprint = spec.get("footprint", HOUSE_FOOTPRINT)
    width, height = footprint
    offset_x = width + 1
    offset_y = height // 2
    return grid_x + offset_x, grid_y + offset_y


class House:
    """Renders the cottage sprite."""

    def __init__(self, variant="house"):
        self.default_variant = variant
        self.images = {}
        self.preview_images = {}
        for name, spec in HOUSE_VARIANTS.items():
            image_path = Path(__file__).resolve().parents[2] / spec["asset"]
            sheet = load_sheet(image_path)
            if name == "player_house":
                # player_house.png is wider than the house render box.
                # Scale to fit within render_size preserving aspect
                # ratio so it isn't warped, and align to the bottom so it
                # sits on the ground like the other houses.
                src_w, src_h = sheet.get_size()
                tgt_w, tgt_h = spec["render_size"]
                scale = min(tgt_w / src_w, tgt_h / src_h)
                new_w = max(1, round(src_w * scale))
                new_h = max(1, round(src_h * scale))
                fitted = pygame.transform.scale(sheet, (new_w, new_h))
                canvas = pygame.Surface(spec["render_size"], pygame.SRCALPHA)
                canvas.blit(fitted, ((tgt_w - new_w) // 2, tgt_h - new_h))
                scaled = canvas
            else:
                # Use scale (nearest-neighbor) not smoothscale so pixel-art
                # edges stay crisp instead of blurring/splitting.
                scaled = pygame.transform.scale(sheet, spec["render_size"])
            self.images[name] = scaled
            self.preview_images[name] = make_preview_surface(
                scaled,
                spec["preview_size"],
            )
        self.image = self.images[variant]
        self.preview_image = self.preview_images[variant]

    def ground_anchor(self, ground_position, variant=None):
        """Front corner of the footprint, where the walls meet the ground."""
        name = variant or self.default_variant
        spec = HOUSE_VARIANTS.get(name, {})
        width, height = spec.get("footprint", HOUSE_FOOTPRINT)
        return (
            ground_position[0]
            + (width - height) * HOUSE_HALF_TILE_WIDTH,
            ground_position[1]
            + (width + height - 1) * HOUSE_HALF_TILE_HEIGHT,
        )

    def get_rect(self, ground_position, variant=None):
        name = variant or self.default_variant
        image = self.images[name]
        anchor_x, anchor_y = self.ground_anchor(ground_position, variant=name)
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
