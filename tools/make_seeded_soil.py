"""Paint planted spinach seeds onto the tilled-soil diamond.

The player can sow spinach seeds on tilled ground, and the soil needs art that
reads as "seeds are in here" instead of plain furrows. This tool takes
assets/tiles/settlement/tilled_0.png and drops little seed holes with a pale
seed sitting in each one along the furrows, writing the result to
assets/tiles/settlement/seeded_0.png so it loads through the normal tile
pipeline.
"""

from pathlib import Path

import pygame


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TILLED_PATH = PROJECT_ROOT / "assets/tiles/settlement/tilled_0.png"
OUTPUT_PATH = PROJECT_ROOT / "assets/tiles/settlement/seeded_0.png"

# Seeds stay inside a smaller diamond, matching where the furrows are painted.
SEED_DIAMOND = ((80, 10), (134, 40), (80, 70), (26, 40))
HOLE_COLOR = (44, 30, 18)
SEED_COLOR = (206, 176, 112)
SEED_SHADOW = (120, 96, 58)
# One seed per furrow, laid out in the same (2, 1) direction as the ridges.
SEEDS = (
    (80, 18),
    (86, 22),
    (62, 34),
    (92, 34),
    (98, 40),
    (74, 46),
    (104, 46),
    (58, 50),
    (80, 58),
)


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    tile = pygame.image.load(str(TILLED_PATH)).convert_alpha()

    art = pygame.Surface(tile.get_size(), pygame.SRCALPHA)
    for seed_x, seed_y in SEEDS:
        # A dark hole in the furrow with a tilted seed resting in it.
        pygame.draw.ellipse(
            art,
            HOLE_COLOR,
            pygame.Rect(seed_x - 4, seed_y - 2, 8, 5),
        )
        pygame.draw.ellipse(
            art,
            SEED_SHADOW,
            pygame.Rect(seed_x - 3, seed_y - 4, 7, 4),
        )
        pygame.draw.ellipse(
            art,
            SEED_COLOR,
            pygame.Rect(seed_x - 3, seed_y - 5, 6, 3),
        )

    mask = pygame.Surface(tile.get_size(), pygame.SRCALPHA)
    pygame.draw.polygon(mask, (255, 255, 255, 255), SEED_DIAMOND)
    art.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    tile.blit(art, (0, 0))

    pygame.image.save(tile, str(OUTPUT_PATH))
    print(f"wrote {OUTPUT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
