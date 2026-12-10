import sys

sys.path.insert(0, "c:/Users/Fujitsu/Documents/Cyrus Coding/diablo remake")

import pygame

from obj.house.house import HOUSE_VARIANTS, House

print("HOUSE_VARIANTS:", list(HOUSE_VARIANTS.keys()))
for name, spec in HOUSE_VARIANTS.items():
    print(
        "  %s: label=%s, render_size=%s, preview_size=%s"
        % (
            name,
            spec["label"],
            spec["render_size"],
            spec["preview_size"],
        )
    )

pygame.init()
pygame.display.set_mode((1, 1))

house = House()
print("Default variant:", house.default_variant)
print("Images:", list(house.images.keys()))
for name, image in house.images.items():
    print("  %s image size: %s" % (name, image.get_size()))

surface = pygame.Surface((400, 300))
surface.fill((50, 50, 50))
house.draw(surface, (200, 250))
print("Drew the house at (200, 250)")

pygame.quit()
print("House module loads and renders OK!")
