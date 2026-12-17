"""Shared world format and asset loading for the editor and game."""

import json
from pathlib import Path

import pygame

from obj.fence.fence import FENCE_VARIANTS
from obj.house.house import HOUSE_VARIANTS
from obj.rock.rock import ROCK_OBJECT, SMALL_ROCK_OBJECT
from obj.statue.statue import STATUE_VARIANTS
from obj.tent.tent import TENT_VARIANTS
from obj.weed.weed import WEED_OBJECT


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORLD_PATH = PROJECT_ROOT / "world.json"
WORLD_FORMAT = "diablo-remake-world"
WORLD_VERSION = 1
OUTDOOR_ATLAS_ASSET = "assets/tiles/outdoor.png"
OUTDOOR_ATLAS_WIDTH = 1601
OUTDOOR_ATLAS_HEIGHT = 4768
OUTDOOR_2_ATLAS_ASSET = "assets/tiles/outdoor_2.png"
OUTDOOR_2_ATLAS_WIDTH = 800
OUTDOOR_2_ATLAS_HEIGHT = 2959
OUTDOOR_TILE_WIDTH = 160
OUTDOOR_TILE_HEIGHT = 80
ATLAS_SIZES = {
    OUTDOOR_ATLAS_ASSET: (OUTDOOR_ATLAS_WIDTH, OUTDOOR_ATLAS_HEIGHT),
    OUTDOOR_2_ATLAS_ASSET: (OUTDOOR_2_ATLAS_WIDTH, OUTDOOR_2_ATLAS_HEIGHT),
}
PLAYER_TENT_OBJECT = "player_tent"
SUPPORTED_WORLD_OBJECTS = (
    frozenset(FENCE_VARIANTS)
    | frozenset(STATUE_VARIANTS)
    | frozenset(TENT_VARIANTS)
    | frozenset(HOUSE_VARIANTS)
    | {PLAYER_TENT_OBJECT}
    | {ROCK_OBJECT}
    | {SMALL_ROCK_OBJECT}
    | {WEED_OBJECT}
)

GRID_WIDTH = 80
GRID_HEIGHT = 65
TILE_WIDTH = 50
TILE_HEIGHT = 25
HALF_TILE_WIDTH = TILE_WIDTH // 2
HALF_TILE_HEIGHT = TILE_HEIGHT // 2

_SOURCE_IMAGES = {}


def new_world():
    return {
        "format": WORLD_FORMAT,
        "version": WORLD_VERSION,
        "width": GRID_WIDTH,
        "height": GRID_HEIGHT,
        "tiles": [
            [
                {
                    "ground": None,
                    "overlay": None,
                    "tree": False,
                    "practice_dummy": False,
                    "object": None,
                }
                for _ in range(GRID_WIDTH)
            ]
            for _ in range(GRID_HEIGHT)
        ],
    }


def resolve_tile_path(asset_path):
    if not isinstance(asset_path, str):
        raise ValueError("Tile asset path must be a string.")

    relative_path = Path(asset_path)
    if (
        relative_path.is_absolute()
        or ".." in relative_path.parts
        or relative_path.parts[:2] != ("assets", "tiles")
    ):
        raise ValueError(f"Tile asset must be inside assets/tiles: {asset_path}")

    resolved_path = (PROJECT_ROOT / relative_path).resolve()
    if PROJECT_ROOT not in resolved_path.parents:
        raise ValueError(f"Tile asset must be inside the project: {asset_path}")
    if not resolved_path.is_file():
        raise FileNotFoundError(f"Tile asset does not exist: {asset_path}")
    return resolved_path


def validate_tile_reference(tile_reference):
    if isinstance(tile_reference, str):
        resolve_tile_path(tile_reference)
        return

    if not isinstance(tile_reference, dict) or set(tile_reference) != {
        "asset",
        "rect",
    }:
        raise ValueError("Tile reference must be an asset path or atlas crop.")
    atlas_size = ATLAS_SIZES.get(tile_reference["asset"])
    if atlas_size is None:
        raise ValueError(
            "Atlas crops must use one of: " + ", ".join(ATLAS_SIZES) + "."
        )
    atlas_width, atlas_height = atlas_size

    rect = tile_reference["rect"]
    if (
        not isinstance(rect, list)
        or len(rect) != 4
        or any(type(value) is not int for value in rect)
    ):
        raise ValueError("Atlas crop rectangle must contain four integers.")

    x, y, width, height = rect
    if (
        x < 0
        or y < 0
        or width != OUTDOOR_TILE_WIDTH
        or height != OUTDOOR_TILE_HEIGHT
        or x % OUTDOOR_TILE_WIDTH
        or y % OUTDOOR_TILE_HEIGHT
        or x + width > atlas_width
        or y + height > atlas_height
    ):
        raise ValueError("Atlas crop rectangle is outside the outdoor tile grid.")
    resolve_tile_path(tile_reference["asset"])


def tile_reference_key(tile_reference):
    if isinstance(tile_reference, str):
        return tile_reference
    return json.dumps(tile_reference, sort_keys=True, separators=(",", ":"))


def load_tile_image(tile_reference):
    validate_tile_reference(tile_reference)
    asset_path = (
        tile_reference
        if isinstance(tile_reference, str)
        else tile_reference["asset"]
    )
    resolved_path = resolve_tile_path(asset_path)

    if isinstance(tile_reference, str):
        image = pygame.image.load(str(resolved_path)).convert_alpha()
    else:
        if resolved_path not in _SOURCE_IMAGES:
            _SOURCE_IMAGES[resolved_path] = pygame.image.load(
                str(resolved_path)
            ).convert_alpha()
        x, y, width, height = tile_reference["rect"]
        image = _SOURCE_IMAGES[resolved_path].subsurface(
            (x, y, width, height)
        ).copy()
        pixels = pygame.PixelArray(image)
        pixels.replace(
            image.map_rgb((255, 255, 255)),
            image.map_rgb((255, 0, 255)),
        )
        del pixels
        image.set_colorkey((255, 0, 255))

    return pygame.transform.scale(image, (TILE_WIDTH, TILE_HEIGHT))


def validate_world(world):
    if not isinstance(world, dict):
        raise ValueError("World data must be a JSON object.")
    if world.get("format") != WORLD_FORMAT:
        raise ValueError("World file has an unsupported format.")
    if world.get("version") != WORLD_VERSION:
        raise ValueError(f"World file version must be {WORLD_VERSION}.")
    if world.get("width") != GRID_WIDTH or world.get("height") != GRID_HEIGHT:
        raise ValueError(
            f"World dimensions must be {GRID_WIDTH} by {GRID_HEIGHT}."
        )

    tiles = world.get("tiles")
    if not isinstance(tiles, list) or len(tiles) != GRID_HEIGHT:
        raise ValueError(f"World must contain {GRID_HEIGHT} tile rows.")

    for row in tiles:
        if not isinstance(row, list) or len(row) != GRID_WIDTH:
            raise ValueError(f"Each world row must contain {GRID_WIDTH} tiles.")
        for cell in row:
            if not isinstance(cell, dict):
                raise ValueError("Each tile must contain ground and overlay data.")
            for obstacle in ("tree", "practice_dummy"):
                if obstacle not in cell:
                    cell[obstacle] = False
                elif type(cell[obstacle]) is not bool:
                    raise ValueError(
                        f"Each tile's {obstacle} value must be a boolean."
                    )
            if cell["tree"] and cell["practice_dummy"]:
                raise ValueError(
                    "A tile cannot contain both a tree and a practice dummy."
                )
            world_object = cell.get("object")
            if "object" not in cell:
                cell["object"] = None
            elif world_object is not None:
                if (
                    not isinstance(world_object, str)
                    or world_object not in SUPPORTED_WORLD_OBJECTS
                ):
                    raise ValueError(f"Unsupported world object: {world_object}")
                if cell["tree"] or cell["practice_dummy"]:
                    raise ValueError(
                        "A tile cannot combine an object with a tree or practice dummy."
                    )
            for layer in ("ground", "overlay"):
                tile_reference = cell.get(layer)
                if tile_reference is not None:
                    validate_tile_reference(tile_reference)
    return world


def load_world(path=WORLD_PATH):
    path = Path(path)
    if not path.exists():
        return new_world()

    world = json.loads(path.read_text(encoding="utf-8"))
    return validate_world(world)


def save_world(world, path=WORLD_PATH):
    validate_world(world)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(world, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(path)
