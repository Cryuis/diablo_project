"""Tree sprite rendering for the world and editor."""

from pathlib import Path

import pygame


TREE_ASSET = "assets/tree/tree.png"
TREE_SOURCE_RECT = pygame.Rect(208, 846, 256, 383)
TREE_RENDER_SIZE = (96, 144)
TREE_PREVIEW_SIZE = (27, 40)
TREE_TRANSPARENT_COLOR = (255, 0, 255)
TREE_IMAGE_PATH = Path(__file__).resolve().parents[2] / TREE_ASSET


class Tree:
    def __init__(self):
        sheet = pygame.image.load(str(TREE_IMAGE_PATH)).convert()
        source = sheet.subsurface(TREE_SOURCE_RECT).copy()
        source.set_colorkey(TREE_TRANSPARENT_COLOR)

        transparent_image = pygame.Surface(source.get_size(), pygame.SRCALPHA)
        transparent_image.blit(source, (0, 0))
        self.image = pygame.transform.smoothscale(
            transparent_image,
            TREE_RENDER_SIZE,
        )
        self.preview_image = pygame.transform.smoothscale(
            self.image,
            TREE_PREVIEW_SIZE,
        )

    def draw(self, surface, ground_position):
        surface.blit(
            self.image,
            self.image.get_rect(midbottom=ground_position),
        )