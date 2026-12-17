"""Fix outdoor ground terrain, town center, roads, shoreline, fences, and statues in world.json.

Preserves the town buildings, central cobbled square layout, market props, and
player house while replacing repetitive grass tiling, ragged town-edge tiles,
and broken paths with seamless Diablo outdoor_2 terrain, a clean cobbled town
center with connected house walkways, riverbanks, wood fences, and carved stone
statues.
"""

import json
import math
import random
from pathlib import Path

from obj.house.house import collision_tiles, house_door_tile, house_door_exit_tile
from obj.rock.rock import ROCK_OBJECT, SMALL_ROCK_OBJECT, rock_collision_tiles


ROOT = Path(__file__).resolve().parents[1]
WORLD_PATH = ROOT / "world.json"
OUTDOOR_2_ASSET = "assets/tiles/outdoor_2.png"
TILE_W = 160
TILE_H = 80
SEED = 20261216


def o2(col, row):
    """Build an atlas tile reference into assets/tiles/outdoor_2.png."""
    return {
        "asset": OUTDOOR_2_ASSET,
        "rect": [col * TILE_W, row * TILE_H, TILE_W, TILE_H],
    }


# Lush seamless Diablo grass tiles from outdoor_2.png.
GRASS_MAIN = [
    o2(c, r)
    for r in (5, 6, 7, 8)
    for c in range(5)
]
GRASS_DEEP = [
    o2(0, 7), o2(1, 7), o2(2, 7), o2(3, 7), o2(4, 7),
    o2(2, 26), o2(3, 26), o2(4, 26),
    o2(2, 27), o2(3, 27),
    o2(0, 28), o2(1, 28), o2(2, 28), o2(3, 28),
]
GRASS_MEADOW = [
    o2(0, 5), o2(1, 5), o2(2, 5), o2(3, 5),
    o2(0, 8), o2(1, 8), o2(2, 8), o2(3, 8),
    o2(2, 22), o2(3, 22), o2(4, 22),
    o2(2, 23), o2(4, 23), o2(2, 24),
]

# Grass-to-dirt transition tiles for road shoulders, groves, and yards.
GRASS_DIRT_EDGE = [
    o2(0, 1), o2(1, 1), o2(2, 1), o2(3, 1), o2(4, 1),
    o2(0, 10), o2(1, 10), o2(2, 10), o2(3, 10), o2(4, 10),
    o2(0, 18), o2(1, 18), o2(2, 18),
    o2(0, 19), o2(1, 19), o2(2, 19),
    o2(0, 20), o2(1, 20),
]

# Packed dirt road tiles (cohesive warm earth without patchy grass).
DIRT_ROAD = [
    o2(0, 3), o2(2, 3), o2(3, 3), o2(4, 3),
    o2(0, 9), o2(1, 9), o2(2, 9), o2(3, 9), o2(4, 9),
    o2(0, 25), o2(1, 25), o2(2, 25), o2(3, 25), o2(4, 25),
]

# Muddy/pebbly shoreline tiles around water.
SHORE_BANK = [
    o2(0, 34), o2(1, 34), o2(2, 34), o2(3, 34), o2(4, 34),
    o2(0, 35), o2(1, 35), o2(2, 35), o2(3, 35), o2(4, 35),
    o2(0, 11), o2(2, 11), o2(3, 11),
]

# Cracked stone / flagstone shrine floor tiles.
SHRINE_STONE = [
    o2(1, 3),
    o2(1, 24),
    o2(1, 0),
    o2(2, 0),
]

COBBLE_TILES = [
    "assets/tiles/settlement/cobble_0.png",
    "assets/tiles/settlement/cobble_1.png",
]


def smooth_noise(x, y):
    """Deterministic multi-octave value blend for organic terrain patches."""
    v1 = math.sin(x * 0.23 + y * 0.17) * math.cos(x * 0.13 - y * 0.29)
    v2 = math.sin(x * 0.47 - y * 0.37 + 1.4) * math.cos(y * 0.41 + 0.7)
    return 0.65 * v1 + 0.35 * v2


def orthogonal_step_path(points):
    """Connect waypoints with 4-connected orthogonal segments (no diagonal gaps)."""
    cells = []
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        x, y = x0, y0
        cells.append((x, y))
        while x != x1 or y != y1:
            dx = x1 - x
            dy = y1 - y
            if abs(dx) >= abs(dy) and dx != 0:
                x += 1 if dx > 0 else -1
            elif dy != 0:
                y += 1 if dy > 0 else -1
            cells.append((x, y))
    return cells


def widen_path(cells, width=2):
    """Widen a 4-connected path cleanly to 2 tiles wide."""
    wide = set()
    for x, y in cells:
        wide.add((x, y))
        if width >= 2:
            wide.add((x + 1, y))
            wide.add((x, y + 1))
    return wide


def is_water(tile):
    g = tile.get("ground")
    return isinstance(g, str) and "water" in g


def main():
    world = json.loads(WORLD_PATH.read_text(encoding="utf-8"))
    width, height = world["width"], world["height"]
    tiles = world["tiles"]
    rng = random.Random(SEED)

    # 1. Identify buildings and clear old placed fences/statues/campfires for idempotency.
    town_buildings = []
    house_blocked = set()
    house_doors = set()
    for y in range(height):
        for x in range(width):
            obj = tiles[y][x].get("object")
            if obj and (obj.startswith("fence") or obj.startswith("statue") or obj == "campfire"):
                tiles[y][x]["object"] = None
                continue
            if obj in ("house", "closed_house", "longhouse", "closed_longhouse", "kubo", "closed_kubo"):
                town_buildings.append((x, y, obj))
                house_blocked.update(collision_tiles(x, y, obj))
                if obj in ("house", "longhouse", "kubo"):
                    house_doors.add(house_door_tile(x, y, obj))
                    house_doors.add(house_door_exit_tile(x, y, obj))

    # Central town square: clean symmetric cobbled plaza between the 6 town houses,
    # keeping (42,24)'s overhang at (43..45, 29) and (58,24)'s overhang at (59..61, 29) clear.
    town_square = (
        {(x, y) for y in range(29, 36) for x in range(47, 56)}
        | {(46, y) for y in range(30, 35)}
        | {(56, y) for y in range(30, 35)}
    )

    # 2. Replace ALL non-water ground tiles with organic seamless grass first (clears old grid tiles).
    for y in range(height):
        for x in range(width):
            cell = tiles[y][x]
            if is_water(cell):
                continue
            n = smooth_noise(x, y) + rng.uniform(-0.18, 0.18)
            if n < -0.25:
                cell["ground"] = rng.choice(GRASS_DEEP)
            elif n > 0.25:
                cell["ground"] = rng.choice(GRASS_MEADOW)
            else:
                cell["ground"] = rng.choice(GRASS_MAIN)

    # 3. Blend forest-floor/dirt transitions around trees & big rocks.
    for y in range(height):
        for x in range(width):
            cell = tiles[y][x]
            if cell["tree"] or cell.get("object") == ROCK_OBJECT:
                for dy in range(-1, 2):
                    for dx in range(-1, 2):
                        nx, ny = x + dx, y + dy
                        if not (0 <= nx < width and 0 <= ny < height):
                            continue
                        if is_water(tiles[ny][nx]):
                            continue
                        if dx == 0 and dy == 0:
                            tiles[ny][nx]["ground"] = rng.choice(GRASS_DIRT_EDGE)
                        elif rng.random() < 0.45:
                            tiles[ny][nx]["ground"] = rng.choice(GRASS_DEEP)

    # 4. Paint natural muddy/pebbly shoreline around the river and pond.
    water_coords = {
        (x, y)
        for y in range(height)
        for x in range(width)
        if is_water(tiles[y][x])
    }
    shore_coords = set()
    for wx, wy in water_coords:
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                nx, ny = wx + dx, wy + dy
                if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in water_coords:
                    shore_coords.add((nx, ny))
    for sx, sy in shore_coords:
        tiles[sy][sx]["ground"] = rng.choice(SHORE_BANK)

    # 5. Build clean, continuous, 2-tile-wide roads & town house doorway spokes.
    west_road = widen_path(
        orthogonal_step_path([(25, 39), (32, 36), (37, 32), (45, 32)]),
        width=2,
    )
    pond_path = widen_path(
        orthogonal_step_path([(31, 35), (30, 29), (28, 24)]),
        width=2,
    )
    south_road = widen_path(
        orthogonal_step_path([(47, 35), (47, 47), (46, 55), (45, 64)]),
        width=2,
    )
    east_road = widen_path(
        orthogonal_step_path([(56, 31), (63, 31), (68, 31)]),
        width=2,
    )
    north_road = widen_path(
        orthogonal_step_path([(47, 28), (47, 21), (47, 14)]),
        width=2,
    )
    # Walkways connecting every town house doorway cleanly to the cobbled square / avenues.
    house_door_paths = (
        # (42, 24) door (47, 27) -> straight down into square / north_road
        {(47, 27), (47, 28)}
        # (50, 22) door (55, 25) -> down into square at (55, 29)
        | {(x, y) for y in range(25, 30) for x in (55, 56)}
        # (58, 24) door (63, 27) -> down into east_road at (63, 31)
        | {(x, y) for y in range(27, 32) for x in (63, 64)}
        # (42, 37) door (47, 40) -> connects cleanly to south_road at (47..48, 35..40)
        | {(x, y) for y in range(36, 41) for x in (47, 48)}
        # (50, 39) door (55, 42) -> up into square at (55, 35)
        | {(x, y) for y in range(35, 43) for x in (55, 56)}
        # (58, 37) door (63, 40) -> up into east_road at (63, 32)
        | {(x, y) for y in range(32, 41) for x in (63, 64)}
    )
    # Soft dirt foundation directly under each house footprint (blended with shoulders).
    house_yards = set(house_blocked)
    farm_yard = {
        (x, y)
        for y in range(36, 41)
        for x in range(25, 29)
    }

    all_road_tiles = {
        (x, y)
        for (x, y) in (
            west_road
            | pond_path
            | south_road
            | east_road
            | north_road
            | house_door_paths
            | farm_yard
        )
        if 0 <= x < width and 0 <= y < height
    } - water_coords - house_blocked

    # Soft grassy-dirt shoulders on 1-tile ring around roads, town square, and house yards.
    shoulder_sources = all_road_tiles | town_square | house_yards
    road_shoulders = set()
    for rx, ry in shoulder_sources:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = rx + dx, ry + dy
            if (
                0 <= nx < width
                and 0 <= ny < height
                and (nx, ny) not in shoulder_sources
                and (nx, ny) not in water_coords
            ):
                road_shoulders.add((nx, ny))

    for sx, sy in road_shoulders:
        if (sx, sy) not in shore_coords:
            tiles[sy][sx]["ground"] = rng.choice(GRASS_DIRT_EDGE)

    for hx, hy in house_yards:
        if 0 <= hx < width and 0 <= hy < height and (hx, hy) not in water_coords:
            tiles[hy][hx]["ground"] = rng.choice(DIRT_ROAD)

    for rx, ry in all_road_tiles:
        tiles[ry][rx]["ground"] = rng.choice(DIRT_ROAD)

    # Paint the crisp central cobbled town square + farmhouse doorstep cobbles.
    for cx, cy in town_square:
        tiles[cy][cx]["ground"] = rng.choice(COBBLE_TILES)
    for cx, cy in ((25, 39), (26, 39), (25, 38), (26, 38)):
        tiles[cy][cx]["ground"] = rng.choice(COBBLE_TILES)

    # Tidy town market props neatly around the cobbled square edges (leaving (50, 32) open).
    for y in range(28, 37):
        for x in range(45, 58):
            if tiles[y][x].get("object") in ("crates", "barrel", "pots", "firewood"):
                tiles[y][x]["object"] = None
    tiles[30][48]["object"] = "crates"
    tiles[30][54]["object"] = "barrel"
    tiles[34][48]["object"] = "pots"
    tiles[34][54]["object"] = "firewood"
    tiles[33][54]["object"] = "campfire"

    # 6. Build stone plazas for the Statues & clear obstacles from roads/plazas/fences.
    west_shrine_plaza = {(x, y) for y in range(28, 31) for x in range(36, 41)}
    east_shrine_plaza = {(x, y) for y in range(29, 35) for x in range(67, 73)}
    north_shrine_plaza = {(x, y) for y in range(11, 16) for x in range(45, 51)}
    pond_overlook_plaza = {(x, y) for y in range(22, 26) for x in range(22, 27)}
    south_shrine_plaza = {(x, y) for y in range(52, 57) for x in range(42, 46)}

    shrine_tiles = (
        west_shrine_plaza
        | east_shrine_plaza
        | north_shrine_plaza
        | pond_overlook_plaza
        | south_shrine_plaza
    ) - water_coords

    for sx, sy in shrine_tiles:
        if rng.random() < 0.55:
            tiles[sy][sx]["ground"] = rng.choice(SHRINE_STONE)
        else:
            tiles[sy][sx]["ground"] = rng.choice(GRASS_DIRT_EDGE)

    # Define fence placements (NO fences around the player's house at (20, 36)).
    # Isometric axes:
    #   increasing x -> down-right (\), so y=const lines use fence_nw / fence_nw_post
    #   increasing y -> down-left  (/), so x=const lines use fence_ne / fence_ne_post
    fence_placements = {}

    # A. Roadside & pasture fence stretches along the West Road and South Trail.
    fence_placements[(35, 35)] = "fence_nw_post"
    fence_placements[(36, 35)] = "fence_nw"
    fence_placements[(37, 35)] = "fence_nw"
    fence_placements[(38, 35)] = "fence_nw"

    fence_placements[(45, 47)] = "fence_ne_post"
    fence_placements[(45, 48)] = "fence_ne"
    fence_placements[(45, 49)] = "fence_ne"
    fence_placements[(45, 50)] = "fence_ne"

    fence_placements[(50, 47)] = "fence_ne_post"
    fence_placements[(50, 48)] = "fence_ne"
    fence_placements[(50, 49)] = "fence_ne"

    # B. Stakes near the eastern forest entrance.
    fence_placements[(66, 29)] = "fence_stakes"
    fence_placements[(66, 33)] = "fence_stakes"

    # Define statue placements.
    statue_placements = {
        # West Wayside Shrine (along the main road between town and farmhouse)
        (38, 29): "statue_head",
        (36, 29): "statue_pillar",
        (40, 29): "statue_pillar",
        # Eastern Forest Ancient Shrine
        (70, 30): "statue_shrine",
        (69, 32): "statue_head",
        (71, 33): "statue_fallen",
        (68, 29): "statue_pillar",
        # Northern Woods Ruined Clearing
        (48, 12): "statue_shrine",
        (46, 12): "statue_pillar",
        (49, 14): "statue_fallen",
        # Pond Overlook Statue
        (24, 23): "statue_head",
        (22, 24): "statue_fallen",
        # South Trail Guardian
        (43, 54): "statue_head",
        (43, 52): "statue_pillar",
    }

    # Clear trees, rocks, and weeds from roads, town square, doors, fences, statues, and plazas.
    clear_objects_zone = (
        all_road_tiles
        | shrine_tiles
        | set(fence_placements)
        | set(statue_placements)
        | house_doors
        | town_square
        | {(x, y) for y in range(22, 44) for x in range(42, 65)}
    )
    for fx, fy in fence_placements:
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                if 0 <= fx + dx < width and 0 <= fy + dy < height:
                    clear_objects_zone.add((fx + dx, fy + dy))
    for sx, sy in statue_placements:
        for dy in range(-1, 3):
            for dx in range(-1, 3):
                if 0 <= sx + dx < width and 0 <= sy + dy < height:
                    clear_objects_zone.add((sx + dx, sy + dy))

    for y in range(height):
        for x in range(width):
            cell = tiles[y][x]
            obj = cell.get("object")
            if obj == ROCK_OBJECT:
                footprint = set(rock_collision_tiles(x, y, ROCK_OBJECT))
                if footprint & (clear_objects_zone | house_blocked | water_coords):
                    cell["object"] = None
            elif (x, y) in clear_objects_zone:
                if cell["tree"]:
                    cell["tree"] = False
                if obj in (SMALL_ROCK_OBJECT, "weed"):
                    cell["object"] = None

    # Place fences and statues (only on clean tiles outside house footprints/water).
    for (fx, fy), variant in fence_placements.items():
        if (fx, fy) in house_blocked or (fx, fy) in water_coords:
            continue
        tiles[fy][fx]["tree"] = False
        tiles[fy][fx]["practice_dummy"] = False
        tiles[fy][fx]["object"] = variant

    for (sx, sy), variant in statue_placements.items():
        if (sx, sy) in house_blocked or (sx, sy) in water_coords:
            continue
        tiles[sy][sx]["tree"] = False
        tiles[sy][sx]["practice_dummy"] = False
        tiles[sy][sx]["object"] = variant

    # Write updated world.json safely.
    tmp_path = WORLD_PATH.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(world, indent=2) + "\n", encoding="utf-8")
    tmp_path.replace(WORLD_PATH)
    print(
        f"Updated {WORLD_PATH.name}: {len(town_square)} town-square tiles, "
        f"{len(all_road_tiles)} road tiles, {len(fence_placements)} fences, "
        f"{len(statue_placements)} statues."
    )


if __name__ == "__main__":
    main()
