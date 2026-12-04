"""Practice-dummy sprite rendering for the world and editor."""

from pathlib import Path

import pygame


PRACTICE_DUMMY_ASSET = "assets/char/mummy.png"
PRACTICE_DUMMY_SOURCE_RECT = pygame.Rect(31, 48, 35, 62)
PRACTICE_DUMMY_RENDER_SIZE = (70, 124)
PRACTICE_DUMMY_PREVIEW_SIZE = (24, 43)
PRACTICE_DUMMY_TRANSPARENT_COLOR = (255, 0, 153)
PRACTICE_DUMMY_BACKGROUND_COLOR = (0, 128, 128)
PRACTICE_DUMMY_IMAGE_PATH = (
    Path(__file__).resolve().parents[2] / PRACTICE_DUMMY_ASSET
)


class PracticeDummy:
    def __init__(self):
        sheet = pygame.image.load(str(PRACTICE_DUMMY_IMAGE_PATH)).convert()
        source = sheet.subsurface(PRACTICE_DUMMY_SOURCE_RECT).copy()
        pixels = pygame.PixelArray(source)
        pixels.replace(
            source.map_rgb(PRACTICE_DUMMY_BACKGROUND_COLOR),
            source.map_rgb(PRACTICE_DUMMY_TRANSPARENT_COLOR),
        )
        del pixels
        source.set_colorkey(PRACTICE_DUMMY_TRANSPARENT_COLOR)

        transparent_image = pygame.Surface(source.get_size(), pygame.SRCALPHA)
        transparent_image.blit(source, (0, 0))
        self.image = pygame.transform.smoothscale(
            transparent_image,
            PRACTICE_DUMMY_RENDER_SIZE,
        )
        self.preview_image = pygame.transform.smoothscale(
            self.image,
            PRACTICE_DUMMY_PREVIEW_SIZE,
        )

    def draw(self, surface, ground_position):
        surface.blit(
            self.image,
            self.image.get_rect(midbottom=ground_position),
        )