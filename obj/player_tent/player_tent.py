"""The player's enterable tent and furnished interior.

The exterior reuses the camp-tent sprite from the settlement palette. Its roof
fades while the player stands inside, revealing a furnished interior.
"""

from pathlib import Path

import pygame

from obj.fence.fence import (
    extract_village_cell,
    make_preview_surface,
)
from obj.tent.tent import TENT_SCALE, TENT_VARIANTS


PLAYER_TENT_INTERIOR_ASSET = "assets/village_obj/village2.png"
PLAYER_TENT_INTERIOR_IMAGE_PATH = (
    Path(__file__).resolve().parents[2] / PLAYER_TENT_INTERIOR_ASSET
)
PLAYER_TENT_INTERIOR_RECT = (3114, 2617, 172, 218)
PLAYER_TENT_GROUND_OFFSET_Y = round(
    TENT_VARIANTS["tent"]["offset_y"] * TENT_SCALE
)
PLAYER_TENT_INSIDE_ALPHA = 0
PLAYER_TENT_FADE_SPEED = 520.0


def load_player_tent_sheet():
    sheet = pygame.image.load(str(PLAYER_TENT_INTERIOR_IMAGE_PATH))
    if pygame.display.get_surface() is not None:
        return sheet.convert()
    return sheet


class PlayerTent:
    """Renders the player's tent and its furnished interior."""

    def __init__(self, exterior, sheet=None):
        self.sheet = sheet if sheet is not None else load_player_tent_sheet()
        self.exterior = exterior
        self.interior = self._load_sprite(
            PLAYER_TENT_INTERIOR_RECT,
            self.exterior.get_size(),
        )
        self.preview_image = make_preview_surface(self.exterior, (40, 44))

    def _load_sprite(self, rect, max_size):
        sprite = extract_village_cell(self.sheet, rect)
        scale = min(max_size[0] / rect[2], max_size[1] / rect[3])
        size = (round(rect[2] * scale), round(rect[3] * scale))
        return pygame.transform.smoothscale(sprite, size)

    def ground_anchor(self, ground_position):
        return (
            ground_position[0],
            ground_position[1] + PLAYER_TENT_GROUND_OFFSET_Y,
        )

    def get_rect(self, ground_position):
        return self.exterior.get_rect(
            midbottom=self.ground_anchor(ground_position)
        )

    def get_interior_rect(self, ground_position):
        return self.interior.get_rect(
            midbottom=self.ground_anchor(ground_position)
        )

    def draw_interior(self, surface, ground_position, alpha=255):
        alpha = max(0, min(255, round(alpha)))
        if alpha <= 0:
            return
        image = self.interior
        if alpha < 255:
            image = image.copy()
            image.set_alpha(alpha)
        surface.blit(image, self.get_interior_rect(ground_position))

    def draw(self, surface, ground_position, alpha=255):
        alpha = max(0, min(255, round(alpha)))
        if alpha <= 0:
            return
        if alpha < 255:
            faded = self.exterior.copy()
            faded.set_alpha(alpha)
            surface.blit(faded, self.get_rect(ground_position))
            return
        surface.blit(self.exterior, self.get_rect(ground_position))
