"""Carved stone statue and ruin monument sprites from village_obj/village2.png."""

from pathlib import Path

import pygame

from obj.fence.fence import extract_village_cell, make_preview_surface


VILLAGE2_ASSET = "assets/village_obj/village2.png"
VILLAGE2_IMAGE_PATH = Path(__file__).resolve().parents[2] / VILLAGE2_ASSET

STATUE_VARIANTS = {
    "statue_head": {
        "label": "Stone head statue",
        "rect": (3064, 1577, 108, 161),
        "size": (66, 98),
        "offset_y": 12,
    },
    "statue_fallen": {
        "label": "Fallen stone statue",
        "rect": (2882, 1637, 148, 107),
        "size": (80, 58),
        "offset_y": 10,
    },
    "statue_pillar": {
        "label": "Carved stone pillar",
        "rect": (2776, 1607, 43, 86),
        "size": (34, 68),
        "offset_y": 10,
    },
    "statue_shrine": {
        "label": "Ruined stone shrine",
        "rect": (2306, 1511, 94, 217),
        "size": (60, 138),
        "offset_y": 12,
    },
}


def load_village2_sheet():
    sheet = pygame.image.load(str(VILLAGE2_IMAGE_PATH))
    if pygame.display.get_surface() is not None:
        return sheet.convert()
    return sheet


class Statue:
    """Renders carved stone statue and monument variants from village2.png."""

    def __init__(self, variant="statue_head", sheet=None):
        self.sheet = sheet if sheet is not None else load_village2_sheet()
        self.default_variant = variant
        self.images = {}
        self.preview_images = {}
        for name, spec in STATUE_VARIANTS.items():
            raw = extract_village_cell(self.sheet, spec["rect"])
            scaled = pygame.transform.smoothscale(raw, spec["size"])
            self.images[name] = scaled
            self.preview_images[name] = make_preview_surface(scaled, (40, 40))
        self.image = self.images[variant]
        self.preview_image = self.preview_images[variant]

    def get_rect(self, ground_position, variant=None):
        name = variant or self.default_variant
        image = self.images[name]
        offset_y = STATUE_VARIANTS[name]["offset_y"]
        anchor = (ground_position[0], ground_position[1] + offset_y)
        return image.get_rect(midbottom=anchor)

    def draw(self, surface, ground_position, variant=None):
        name = variant or self.default_variant
        surface.blit(self.images[name], self.get_rect(ground_position, variant=name))
