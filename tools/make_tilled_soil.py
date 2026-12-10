"""Paint a tilled-soil diamond from the plain settlement dirt tile.

The game marks a tile as tilled when the player works it with the hoe, but the
project has no farmed-ground art. This tool takes assets/tiles/settlement/dirt_0.png
and draws raised furrows across the same 160 x 80 diamond, writing the result to
assets/tiles/settlement/tilled_0.png so it travels through the normal tile
loading pipeline.
"""

from pathlib import Path

import pygame


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DIRT_PATH = PROJECT_ROOT / "assets/tiles/settlement/dirt_0.png"
OUTPUT_PATH = PROJECT_ROOT / "assets/tiles/settlement/tilled_0.png"

DIAMOND = ((80, 0), (160, 40), (80, 80), (0, 40))
# Furrows are clipped to a smaller diamond so a worked patch sits inside the
# tile with plain soil around it instead of reading as striped floorboards.
FURROW_DIAMOND = ((80, 8), (138, 40), (80, 72), (22, 40))
GROOVE_COLOR = (30, 21, 13)
RIDGE_COLOR = (139, 112, 82)


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    tile = pygame.image.load(str(DIRT_PATH)).convert_alpha()

    # Work the soil darker so the fresh furrows stand out from plain dirt.
    tile.fill((190, 180, 168), special_flags=pygame.BLEND_RGB_MULT)

    furrows = pygame.Surface(tile.get_size(), pygame.SRCALPHA)
    # Lines run parallel to the diamond's top-right edge, i.e. along (2, 1).
    for intercept in range(-76, 161, 14):
        start = (intercept - 120, -60)
        end = (intercept + 280, 140)
        pygame.draw.line(furrows, GROOVE_COLOR, start, end, 4)
        pygame.draw.line(
            furrows,
            RIDGE_COLOR,
            (start[0] + 2, start[1] - 4),
            (end[0] + 2, end[1] - 4),
            2,
        )

    mask = pygame.Surface(tile.get_size(), pygame.SRCALPHA)
    pygame.draw.polygon(mask, (255, 255, 255, 255), FURROW_DIAMOND)
    furrows.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    tile.blit(furrows, (0, 0))

    pygame.image.save(tile, str(OUTPUT_PATH))
    print(f"wrote {OUTPUT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
