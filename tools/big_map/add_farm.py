"""Lay out the player's farm south-west of town, and the shops in it.

    python tools/big_map/add_farm.py

Changes only these places in world.json, so edits made elsewhere in the world
editor are kept. Running it again gives the same farm.
"""

import os
from pathlib import Path
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pygame  # noqa: E402

from world_editor.world_data import (  # noqa: E402
    is_water_ground,
    load_world,
    save_world,
)

LEFT, TOP, RIGHT, BOTTOM = 46, 143, 71, 156  # the land that can be plowed
HOUSE = (49, 145)
DOORSTEP = (55, 147)
PATH_ROWS = (146, 147)
ROAD_X = 75  # the road from the town's gate
POND_CENTER, POND_SIZE = (50.5, 152.8), (3.6, 1.9)
OLD_HOUSE = (73, 120)  # in town; a neighbor's hut takes its place
PLACE = "Bukid (Your Farm)"
VILLAGE = [62, 99, 64, 46]  # holds the whole town wall: left, top, width, height
# Which hut in town each shop keeps.
SHOPS = {
    "seeds": (106, 123),
    "vegetables": (111, 130),
    "animals": (85, 134),
    "general": (92, 129),
    "smith": (102, 134),
    "healer": (72, 105),
    "carpenter": (115, 123),
}


def main():
    pygame.display.init()
    pygame.display.set_mode((1, 1))
    world = load_world()
    tiles = world["tiles"]

    def pick(name, count, x, y):
        return f"assets/tiles/world/{name}_{(x * 7 + y * 13 + x * y) % count}.png"

    def dry(x, y):
        return not is_water_ground(tiles[y][x]["ground"])

    # Move the house out of town and let a neighbor have its place.
    for row in tiles:
        for tile in row:
            if tile["object"] == "player_house":
                tile["object"] = None
    tiles[OLD_HOUSE[1]][OLD_HOUSE[0]]["object"] = "closed_kubo"

    # A clean yard.
    for y in range(TOP, BOTTOM + 1):
        for x in range(LEFT, RIGHT + 1):
            if not dry(x, y):
                continue
            tile = tiles[y][x]
            tile.update(ground=pick("grass", 8, x, y), overlay=None, tree=False, object=None)
    # Nothing tall in front of the farm, where it would hide the plots.
    for y in range(TOP, BOTTOM + 5):
        for x in range(LEFT, RIGHT + 5):
            if x > RIGHT or y > BOTTOM:
                tiles[y][x]["tree"] = False
                if tiles[y][x]["object"] in ("small_rock", "bamboo", "banana"):
                    tiles[y][x]["object"] = None

    for x in range(LEFT + 1, RIGHT):
        for y in range(TOP + 1, BOTTOM):
            across = (x - POND_CENTER[0]) / POND_SIZE[0]
            down = (y - POND_CENTER[1]) / POND_SIZE[1]
            if across**2 + down**2 <= 1:
                tiles[y][x]["ground"] = f"assets/tiles/world/river_{(x + y) % 4}_f0.png"

    # A short path from the road to the edge of the farm.
    path = [(x, y) for y in PATH_ROWS for x in range(RIGHT + 1, ROAD_X)]
    for x, y in path:
        tiles[y][x].update(ground=pick("road", 6, x, y), overlay=None, tree=False, object=None)

    tiles[HOUSE[1]][HOUSE[0]]["object"] = "player_house"

    # Shops: an open hut, with a sign beside its door.
    for key, (x, y) in SHOPS.items():
        tiles[y][x]["object"] = "kubo"
        sign = tiles[y][x + 6]
        sign.update(object=f"sign_{key}", tree=False, overlay=None)
        for front in ((x + 6, y + 1), (x + 6, y + 2), (x + 6, y + 3), (x + 7, y + 2)):
            tiles[front[1]][front[0]].update(object=None, tree=False)

    # The practice dummies are no company for townsfolk.
    left, top, width, height = VILLAGE
    for y in range(top, top + height):
        for x in range(left, left + width):
            tiles[y][x]["practice_dummy"] = False
    # Huts that are not shops stay shut; they would open into the player's room.
    for y, row in enumerate(tiles):
        for x, tile in enumerate(row):
            if tile["object"] == "kubo" and (x, y) not in SHOPS.values():
                tile["object"] = "closed_kubo"

    world["farm"] = [LEFT, TOP, RIGHT - LEFT + 1, BOTTOM - TOP + 1]
    world["village"] = VILLAGE
    world["shops"] = {key: list(place) for key, place in SHOPS.items()}
    world["spawn"] = [DOORSTEP[0] + 1, DOORSTEP[1]]
    places = [place for place in world["places"] if place["name"] != PLACE]
    world["places"] = [{"name": PLACE, "at": [57, 149], "radius": 14}] + places
    save_world(world)
    print("Farm and shops built.")


if __name__ == "__main__":
    main()
