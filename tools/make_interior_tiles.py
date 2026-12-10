"""Crop the wooden floor diamonds out of the interior concept sheet.

assets/village_obj/interrior.png is the furnished-room reference art. Its
"FLOOR TILES" row holds four isometric plank diamonds on a transparent
background, and the cottage interior uses those instead of the old settlement
floor art. This tool writes each diamond to assets/tiles/settlement/ so it can
travel through the normal tile-reference pipeline.
"""

from pathlib import Path

import pygame


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SHEET_PATH = PROJECT_ROOT / "assets/village_obj/interrior.png"
OUTPUT_DIR = PROJECT_ROOT / "assets/tiles/settlement"

# Tight bounds of the four clean diamonds in the sheet's FLOOR TILES row.
TILE_RECTS = (
    (4, 456, 165, 86),
    (177, 455, 165, 87),
    (349, 456, 165, 86),
    (522, 456, 165, 86),
)


def main():
    sheet = pygame.image.load(str(SHEET_PATH))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for index, rect in enumerate(TILE_RECTS):
        tile = sheet.subsurface(pygame.Rect(rect)).copy()
        output_path = OUTPUT_DIR / f"interior_floor_{index}.png"
        pygame.image.save(tile, str(output_path))
        print(f"wrote {output_path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
