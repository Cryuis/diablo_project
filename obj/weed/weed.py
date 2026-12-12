"""Small decorative weed tufts for the farm world."""

import random

import pygame


WEED_OBJECT = "weed"
WEED_RENDER_SIZE = (40, 30)
WEED_PREVIEW_SIZE = (28, 21)
WEED_VARIANT_COUNT = 8


class Weed:
    """Procedurally drawn tufts that decorate tiles without blocking them."""

    def __init__(self):
        self.images = [self._make_variant(seed) for seed in range(WEED_VARIANT_COUNT)]
        self.preview_image = pygame.transform.smoothscale(
            self.images[2],
            WEED_PREVIEW_SIZE,
        )

    @staticmethod
    def _make_variant(seed):
        rng = random.Random(seed)
        scale = 2
        image = pygame.Surface(
            (WEED_RENDER_SIZE[0] * scale, WEED_RENDER_SIZE[1] * scale),
            pygame.SRCALPHA,
        )
        base_x = image.get_width() // 2
        base_y = image.get_height() - 2
        colors = (
            (49, 71, 34),
            (68, 91, 39),
            (86, 107, 46),
            (116, 128, 55),
        )
        count = rng.randint(6, 9)
        for _ in range(count):
            start_x = base_x + rng.randint(-5, 5) * scale
            end_x = base_x + rng.randint(-16, 16) * scale
            end_y = rng.randint(5, 22) * scale
            mid_x = (start_x + end_x) // 2 + rng.randint(-2, 2) * scale
            mid_y = (base_y + end_y) // 2
            points = ((start_x, base_y), (mid_x, mid_y), (end_x, end_y))
            color = rng.choice(colors)
            pygame.draw.lines(image, (28, 42, 23, 220), False, points, 4)
            pygame.draw.lines(image, (*color, 255), False, points, 2)

            leaf_side = rng.choice((-1, 1))
            leaf_x = mid_x + leaf_side * rng.randint(3, 7) * scale
            leaf_y = mid_y + rng.randint(-2, 3) * scale
            leaf = [
                (mid_x, mid_y),
                (leaf_x, leaf_y - 2 * scale),
                (leaf_x + leaf_side * 3 * scale, leaf_y),
                (leaf_x, leaf_y + 2 * scale),
            ]
            pygame.draw.polygon(image, (*color, 245), leaf)

        if seed % 3 == 0:
            flower_x = base_x + rng.randint(-8, 8) * scale
            flower_y = rng.randint(5, 13) * scale
            pygame.draw.circle(image, (202, 177, 91, 255), (flower_x, flower_y), 2 * scale)
        return pygame.transform.smoothscale(image, WEED_RENDER_SIZE)

    def draw(self, surface, ground_position):
        variation = (
            round(ground_position[0]) * 31
            + round(ground_position[1]) * 17
        ) % len(self.images)
        image = self.images[variation]
        surface.blit(image, image.get_rect(midbottom=ground_position))
