"""Rock sprite rendering for the world and editor."""

from pathlib import Path

import pygame


ROCK_OBJECT = "rock"
SMALL_ROCK_OBJECT = "small_rock"
ROCK_OBJECTS = frozenset((ROCK_OBJECT, SMALL_ROCK_OBJECT))
ROCK_ASSET = "assets/tiles/rock.png"
ROCK_IMAGE_PATH = Path(__file__).resolve().parents[2] / ROCK_ASSET
ROCK_SOURCE_RECT = pygame.Rect(263, 298, 503, 436)
ROCK_RENDER_SIZE = (110, 96)
ROCK_PREVIEW_SIZE = (38, 34)
SMALL_ROCK_RENDER_SIZE = (54, 45)
SMALL_ROCK_PREVIEW_SIZE = (32, 27)


def rock_collision_tiles(grid_x, grid_y, rock_object=ROCK_OBJECT):
    """Grid cells occupied by a rock's solid base."""
    width, height = (
        (1, 1)
        if rock_object == SMALL_ROCK_OBJECT
        else (2, 2)
    )
    return [
        (grid_x + dx, grid_y + dy)
        for dy in range(height)
        for dx in range(width)
    ]


class Rock:
    """A blocking boulder that can be placed in the world editor."""

    def __init__(self):
        source = pygame.image.load(str(ROCK_IMAGE_PATH))
        if pygame.display.get_surface() is not None:
            source = source.convert_alpha()
        source = source.subsurface(ROCK_SOURCE_RECT).copy()
        self.image = pygame.transform.smoothscale(
            source,
            ROCK_RENDER_SIZE,
        )
        self.preview_image = pygame.transform.smoothscale(
            self.image,
            ROCK_PREVIEW_SIZE,
        )
        self.small_image = pygame.transform.smoothscale(
            source,
            SMALL_ROCK_RENDER_SIZE,
        )
        self.small_preview_image = pygame.transform.smoothscale(
            self.small_image,
            SMALL_ROCK_PREVIEW_SIZE,
        )

    def get_rect(self, ground_position, variant=ROCK_OBJECT):
        image = (
            self.small_image
            if variant == SMALL_ROCK_OBJECT
            else self.image
        )
        anchor = ground_position
        if variant == ROCK_OBJECT:
            anchor = (ground_position[0], ground_position[1] + 12)
        return image.get_rect(midbottom=anchor)

    def draw(self, surface, ground_position, variant=ROCK_OBJECT):
        image = self.small_image if variant == SMALL_ROCK_OBJECT else self.image
        surface.blit(image, self.get_rect(ground_position, variant))
