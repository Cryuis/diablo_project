"""
tools/assemble_house.py
Assemble a game-ready isometric house from cleaned sprites.json.
Composites wall/pillar pieces with bottom-center anchoring and Y-sorting,
exports house_asset.png.
"""

import json
import sys
from pathlib import Path

import pygame

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_PNG = PROJECT_ROOT / "assets" / "tiles" / "outdoor_extra_clean.png"
ATLAS_JSON = PROJECT_ROOT / "sprites.json"
OUTPUT_PNG = PROJECT_ROOT / "house_asset.png"

# House candidate filters (tweak after inspecting sprites.json)
MIN_HOUSE_WIDTH = 100
MIN_HOUSE_HEIGHT = 200
MAX_HOUSE_WIDTH = 600
MAX_HOUSE_HEIGHT = 600

# If you know exact sprite IDs after reviewing sprites.json, uncomment:
# HOUSE_SPRITE_IDS = [7, 8, 12]  # example IDs
HOUSE_SPRITE_IDS = [40]  # single tall stone wall section as base house asset


def load_atlas():
    with open(ATLAS_JSON) as f:
        return json.load(f)


def select_house_sprites(atlas, explicit_ids=None):
    """Return list of sprite dicts to use for the house."""
    all_sprites = atlas["sprites"]
    if explicit_ids is not None:
        id_set = set(explicit_ids)
        return [s for s in all_sprites if s["atlas_id"] in id_set]

    # Auto-select by size: architectural pieces are tall and substantial
    candidates = [
        s for s in all_sprites
        if MIN_HOUSE_WIDTH <= s["w"] <= MAX_HOUSE_WIDTH
        and MIN_HOUSE_HEIGHT <= s["h"] <= MAX_HOUSE_HEIGHT
    ]
    candidates.sort(key=lambda s: s["y"])  # painter's: back (smaller y) first
    return candidates


def assemble_house(atlas, sprite_list):
    """Composite sprites into a single isometric house with bottom-center anchor."""
    sheet = pygame.image.load(str(CLEAN_PNG)).convert_alpha()

    # Determine canvas bounds from sprite rects (relative positions preserved)
    min_x = min(s["x"] for s in sprite_list)
    min_y = min(s["y"] for s in sprite_list)
    max_x = max(s["x"] + s["w"] for s in sprite_list)
    max_y = max(s["y"] + s["h"] for s in sprite_list)

    canvas_w = max_x - min_x
    canvas_h = max_y - min_y

    # Add padding so bottom-center anchor has room
    padding = 64
    surface = pygame.Surface((canvas_w + padding * 2, canvas_h + padding * 2),
                             pygame.SRCALPHA)

    # Bottom-center anchor: bottom of house at y=padding, center x at padding+canvas_w/2
    anchor_x = padding + canvas_w // 2
    anchor_y = padding + canvas_h  # bottom edge of canvas = house bottom

    # Painter's algorithm: sort by bottom-Y (largest bottom first = drawn first / back-most)
    # In screen space, lower Y = further back. We draw from smallest bottom-Y to largest.
    def sort_key(s):
        return s["y"] + s["h"]  # bottom edge in source

    ordered = sorted(sprite_list, key=sort_key)

    for sprite in ordered:
        # Extract sprite subsurface
        rect = pygame.Rect(sprite["x"], sprite["y"], sprite["w"], sprite["h"])
        sprite_img = sheet.subsurface(rect).copy()

        # Position: align sprite's bottom-center to local anchor offset
        dx = sprite["x"] - min_x + sprite["w"] // 2
        dy = sprite["y"] - min_y + sprite["h"]

        blit_x = anchor_x - dx
        blit_y = anchor_y - dy
        surface.blit(sprite_img, (blit_x, blit_y))

    return surface


def main():
    if not CLEAN_PNG.exists():
        print(f"ERROR: {CLEAN_PNG} not found. Run clean_sprites.py first.", file=sys.stderr)
        sys.exit(1)
    if not ATLAS_JSON.exists():
        print(f"ERROR: {ATLAS_JSON} not found. Run clean_sprites.py first.", file=sys.stderr)
        sys.exit(1)

    pygame.init()
    pygame.display.set_mode((1, 1))  # headless surface creation

    atlas = load_atlas()
    sprites = select_house_sprites(atlas, HOUSE_SPRITE_IDS)

    if not sprites:
        print("ERROR: No house sprites selected. Edit HOUSE_SPRITE_IDS or size filters.", file=sys.stderr)
        sys.exit(1)

    print(f"Assembling house from {len(sprites)} sprites:")
    for s in sprites:
        print(f"  id={s['atlas_id']} x={s['x']} y={s['y']} w={s['w']} h={s['h']}")

    house_surface = assemble_house(atlas, sprites)
    pygame.image.save(house_surface, str(OUTPUT_PNG))
    print(f"Exported house asset: {OUTPUT_PNG} ({house_surface.get_size()})")

    pygame.quit()


if __name__ == "__main__":
    main()