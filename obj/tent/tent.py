"""Tent, shelter, and camp prop sprites from village_obj/village.png."""

import pygame

from obj.fence.fence import (
    extract_village_cell,
    load_village_sheet,
    make_preview_surface,
)


TENT_VARIANTS = {
    "tent": {
        "label": "Camp tent",
        "rect": (3211, 781, 231, 151),
        "size": (116, 76),
        "offset_y": 14,
        "blocks": True,
    },
    "shelter": {
        "label": "Canvas shelter",
        "rect": (30, 802, 233, 139),
        "size": (112, 67),
        "offset_y": 12,
        "blocks": True,
    },
    "supply_stack": {
        "label": "Supply stack",
        "rect": (2480, 472, 160, 156),
        "size": (58, 56),
        "offset_y": 10,
        "blocks": True,
    },
    "crates": {
        "label": "Wood crates",
        "rect": (2887, 559, 119, 68),
        "size": (48, 27),
        "offset_y": 6,
        "blocks": True,
    },
    "barrel": {
        "label": "Wood barrel",
        "rect": (2105, 530, 121, 101),
        "size": (44, 36),
        "offset_y": 8,
        "blocks": True,
    },
    "campfire": {
        "label": "Campfire pit",
        "rect": (523, 871, 86, 64),
        "size": (36, 27),
        "offset_y": 6,
        "blocks": True,
    },
    "firewood": {
        "label": "Firewood pile",
        "rect": (674, 880, 89, 46),
        "size": (37, 19),
        "offset_y": 6,
        "blocks": True,
    },
    "pots": {
        "label": "Clay pots",
        "rect": (3054, 875, 78, 63),
        "size": (35, 28),
        "offset_y": 6,
        "blocks": True,
    },
}


# Settlement props keep the same on-screen proportion to fences.
TENT_SCALE = 4 / 3


class Tent:
    """Renders camp tents and settlement props from assets/village_obj/village.png."""

    def __init__(self, variant="tent", sheet=None):
        self.sheet = sheet if sheet is not None else load_village_sheet()
        self.default_variant = variant
        self.images = {}
        self.preview_images = {}
        for name, spec in TENT_VARIANTS.items():
            raw = extract_village_cell(self.sheet, spec["rect"])
            scaled = pygame.transform.smoothscale(
                raw,
                (
                    round(spec["size"][0] * TENT_SCALE),
                    round(spec["size"][1] * TENT_SCALE),
                ),
            )
            self.images[name] = scaled
            self.preview_images[name] = make_preview_surface(scaled, (44, 38))
        self.image = self.images[variant]
        self.preview_image = self.preview_images[variant]

    def get_rect(self, ground_position, variant=None):
        name = variant or self.default_variant
        image = self.images[name]
        offset_y = round(TENT_VARIANTS[name]["offset_y"] * TENT_SCALE)
        anchor = (ground_position[0], ground_position[1] + offset_y)
        return image.get_rect(midbottom=anchor)

    def draw(self, surface, ground_position, variant=None):
        name = variant or self.default_variant
        surface.blit(
            self.images[name],
            self.get_rect(ground_position, variant=name),
        )
