"""Scatter small blocking rocks into the expanded farm world."""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORLD_PATH = ROOT / "world.json"
ROCK_OBJECT = "rock"
SMALL_ROCK_OBJECT = "small_rock"
COUNT = 90
SEED = 20261213


def rock_collision_tiles(grid_x, grid_y):
    return [
        (grid_x + dx, grid_y + dy)
        for dy in range(2)
        for dx in range(2)
    ]


def main():
    world = json.loads(WORLD_PATH.read_text(encoding="utf-8"))
    width, height = world["width"], world["height"]
    tiles = world["tiles"]
    for row in tiles:
        for cell in row:
            if cell.get("object") == SMALL_ROCK_OBJECT:
                cell["object"] = None
    occupied = {
        point
        for y, row in enumerate(tiles)
        for x, cell in enumerate(row)
        if cell.get("object") == ROCK_OBJECT
        for point in rock_collision_tiles(x, y)
    }
    rng = random.Random(SEED)
    candidates = [
        (x, y)
        for y, row in enumerate(tiles)
        for x, cell in enumerate(row)
        if 0 <= x < width
        and 0 <= y < height
        and not (18 <= x < 62 and 18 <= y < 46)
        and (x, y) not in occupied
        and not cell["tree"]
        and not cell["practice_dummy"]
        and cell.get("object") is None
    ]
    rng.shuffle(candidates)
    small_rocks = []
    for position in candidates:
        if any(
            abs(position[0] - placed[0]) + abs(position[1] - placed[1]) < 3
            for placed in small_rocks
        ):
            continue
        x, y = position
        tiles[y][x]["object"] = SMALL_ROCK_OBJECT
        small_rocks.append(position)
        if len(small_rocks) == COUNT:
            break
    if len(small_rocks) != COUNT:
        raise ValueError(f"Could only place {len(small_rocks)} of {COUNT} rocks.")

    temporary_path = WORLD_PATH.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(world, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(WORLD_PATH)
    print(f"Added {len(small_rocks)} small rocks.")


if __name__ == "__main__":
    main()
