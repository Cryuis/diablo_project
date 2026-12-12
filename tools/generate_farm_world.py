"""Expand the existing 40 x 24 settlement into an 80 x 65 farm world."""

import json
import random
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORLD_PATH = ROOT / "world.json"
OLD_WIDTH, OLD_HEIGHT = 40, 24
NEW_WIDTH, NEW_HEIGHT = 80, 65
OLD_X = (NEW_WIDTH - OLD_WIDTH) // 2
OLD_Y = (NEW_HEIGHT - OLD_HEIGHT) // 2
WEED_OBJECT = "weed"
ROCK_OBJECT = "rock"
GRASS_TILES = tuple(
    f"assets/tiles/settlement/grass_{index}.png"
    for index in range(4)
)
SEED = 20261212


def empty_tile(ground):
    return {
        "ground": ground,
        "overlay": None,
        "tree": False,
        "practice_dummy": False,
        "object": None,
    }


def main():
    world = json.loads(WORLD_PATH.read_text(encoding="utf-8"))
    if world.get("width") != OLD_WIDTH or world.get("height") != OLD_HEIGHT:
        raise ValueError(
            "Expected the original 40 x 24 world; refusing to overwrite a "
            "world with unexpected dimensions."
        )
    old_tiles = world["tiles"]
    rng = random.Random(SEED)
    tiles = [
        [empty_tile(rng.choice(GRASS_TILES)) for _ in range(NEW_WIDTH)]
        for _ in range(NEW_HEIGHT)
    ]
    for old_y, row in enumerate(old_tiles):
        for old_x, tile in enumerate(row):
            tiles[OLD_Y + old_y][OLD_X + old_x] = tile

    protected = {
        (x, y)
        for y in range(max(0, OLD_Y - 2), min(NEW_HEIGHT, OLD_Y + OLD_HEIGHT + 2))
        for x in range(max(0, OLD_X - 2), min(NEW_WIDTH, OLD_X + OLD_WIDTH + 2))
    }
    open_tiles = [
        (x, y)
        for y in range(NEW_HEIGHT)
        for x in range(NEW_WIDTH)
        if (x, y) not in protected
    ]

    def add_cluster(count, items_per_cluster, kind):
        placed = 0
        attempts = 0
        while placed < count and attempts < count * 12:
            attempts += 1
            center_x, center_y = rng.choice(open_tiles)
            for _ in range(items_per_cluster):
                dx, dy = rng.randint(-3, 3), rng.randint(-3, 3)
                if dx * dx + dy * dy > 10:
                    continue
                x, y = center_x + dx, center_y + dy
                if not (0 <= x < NEW_WIDTH and 0 <= y < NEW_HEIGHT):
                    continue
                if (x, y) in protected:
                    continue
                cell = tiles[y][x]
                if cell["tree"] or cell["practice_dummy"] or cell["object"]:
                    continue
                if kind == "tree":
                    cell["tree"] = True
                else:
                    cell["object"] = kind
                placed += 1
                if placed >= count:
                    break

    add_cluster(250, 5, "tree")
    add_cluster(90, 4, ROCK_OBJECT)
    add_cluster(320, 6, WEED_OBJECT)

    world["width"] = NEW_WIDTH
    world["height"] = NEW_HEIGHT
    world["tiles"] = tiles
    temporary_path = WORLD_PATH.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(world, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(WORLD_PATH)
    print("Expanded world to 80 x 65 tiles.")
    print("Generated 250 trees, 90 rocks, and 320 weed tufts.")


if __name__ == "__main__":
    main()
