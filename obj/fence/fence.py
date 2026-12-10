"""Wood fence sprite rendering from village_obj/village.png for the world and editor."""

from pathlib import Path

import pygame


VILLAGE_ASSET = "assets/village_obj/village.png"
VILLAGE_IMAGE_PATH = Path(__file__).resolve().parents[2] / VILLAGE_ASSET
FENCE_TRANSPARENT_COLOR = (255, 0, 255)
FENCE_CELL_WIDTH = 160
FENCE_CELL_TOP = 6
FENCE_CELL_HEIGHT = 314
FENCE_RENDER_SIZE = (64, 125)
FENCE_PREVIEW_SIZE = (24, 47)
FENCE_GROUND_OFFSET_Y = 16

# Column specs in row 0 of assets/village_obj/village.png.
FENCE_VARIANTS = {
    "fence_ne": {
        "label": "Wood fence /",
        "columns": (23,),
    },
    "fence_ne_post": {
        "label": "Wood fence / post",
        "columns": (22,),
    },
    "fence_nw": {
        "label": "Wood fence \\",
        "columns": (19,),
    },
    "fence_nw_post": {
        "label": "Wood fence \\ post",
        "columns": (20,),
    },
    "fence_corner": {
        "label": "Wood fence corner",
        "columns": (22, 19),
    },
    "fence_gate_ne": {
        "label": "Fence gatepost /",
        "columns": (21,),
    },
    "fence_gate_nw": {
        "label": "Fence gatepost \\",
        "columns": (24,),
    },
    "fence_stakes": {
        "label": "Wood stakes",
        "columns": (29,),
    },
}


def load_village_sheet():
    sheet = pygame.image.load(str(VILLAGE_IMAGE_PATH))
    if pygame.display.get_surface() is not None:
        return sheet.convert()
    return sheet


def extract_village_cell(sheet, rect):
    """Extract a sprite rectangle from village.png with magenta transparency."""
    source = sheet.subsurface(pygame.Rect(rect)).copy()
    source.set_colorkey(FENCE_TRANSPARENT_COLOR)
    transparent_image = pygame.Surface(source.get_size(), pygame.SRCALPHA)
    transparent_image.blit(source, (0, 0))
    return transparent_image


def build_fence_surface(sheet, columns):
    """Compose one or more row-0 fence columns into a scaled transparent surface."""
    composite = pygame.Surface(
        (FENCE_CELL_WIDTH, FENCE_CELL_HEIGHT),
        pygame.SRCALPHA,
    )
    for column in columns:
        cell_rect = (
            column * FENCE_CELL_WIDTH,
            FENCE_CELL_TOP,
            FENCE_CELL_WIDTH,
            FENCE_CELL_HEIGHT,
        )
        composite.blit(extract_village_cell(sheet, cell_rect), (0, 0))
    return pygame.transform.smoothscale(composite, FENCE_RENDER_SIZE)


def make_preview_surface(image, max_size):
    """Scale an object sprite proportionally to fit inside a palette preview cell."""
    width, height = image.get_size()
    max_width, max_height = max_size
    scale = min(max_width / width, max_height / height)
    preview_size = (
        max(1, round(width * scale)),
        max(1, round(height * scale)),
    )
    return pygame.transform.smoothscale(image, preview_size)


class Fence:
    """Renders wood fence variants sourced from assets/village_obj/village.png."""

    def __init__(self, variant="fence_ne", sheet=None):
        self.sheet = sheet if sheet is not None else load_village_sheet()
        self.default_variant = variant
        self.images = {
            name: build_fence_surface(self.sheet, spec["columns"])
            for name, spec in FENCE_VARIANTS.items()
        }
        self.preview_images = {
            name: make_preview_surface(image, (34, 38))
            for name, image in self.images.items()
        }
        self.image = self.images[variant]
        self.preview_image = self.preview_images[variant]

    def get_rect(self, ground_position, variant=None):
        name = variant or self.default_variant
        image = self.images[name]
        anchor = (ground_position[0], ground_position[1] + FENCE_GROUND_OFFSET_Y)
        return image.get_rect(midbottom=anchor)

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
